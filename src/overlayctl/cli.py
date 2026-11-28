import argparse
import csv
import json
from pathlib import Path
import sys
from typing import Any

from ledger.overlay_chain import OverlayAuditLedger
from overlayctl.evaluator import evaluate_all_overlays

ALLOWED_PROVIDERS = {
    "wireguard-overlay",
    "ipsec-esp-tunnel",
    "hybrid-burst-fabric",
    "key-rotation-quorum",
}
ALLOWED_CIPHERS = {
    "CHACHA20_POLY1305",
    "AES_256_GCM_256",
    "AES_128_GCM_128",
    "NOISE_IK_CHACHA20",
}
ALLOWED_ENVIRONMENTS = {"prod", "staging", "dev", "burst-pool", "dr-failover"}

REQUIRED_KEYS = {
    "overlay_id",
    "provider",
    "environment",
    "cipher_suite",
    "source_cloud_region",
    "target_cloud_region",
    "peer_count",
    "quorum_peers_online",
    "physical_mtu",
    "encap_overhead_bytes",
    "target_burst_gbps",
    "measured_burst_gbps",
    "max_rtt_ms",
    "measured_rtt_ms",
    "rekey_interval_sec",
    "max_rekey_interval_sec",
    "replay_window_size",
    "min_replay_window_size",
    "key_rotation_healthy",
    "anti_replay_healthy",
    "owner_team",
}


def parse_flat_yaml(text: str) -> dict[str, Any]:
    parsed: dict[str, Any] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        if val.lower() == "true":
            parsed[key] = True
        elif val.lower() == "false":
            parsed[key] = False
        else:
            try:
                parsed[key] = int(val)
            except ValueError:
                try:
                    parsed[key] = float(val)
                except ValueError:
                    parsed[key] = val
    return parsed


def validate_overlay_spec(spec: dict[str, Any]) -> tuple[bool, list[str]]:
    errors: list[str] = []
    missing = sorted(REQUIRED_KEYS - set(spec.keys()))
    if missing:
        errors.append(f"missing required keys: {', '.join(missing)}")
        return False, errors

    extra = sorted(set(spec.keys()) - REQUIRED_KEYS)
    if extra:
        errors.append(f"unexpected keys: {', '.join(extra)}")

    if len(str(spec["overlay_id"])) < 4:
        errors.append("overlay_id must be at least 4 characters")

    provider = str(spec["provider"])
    if provider not in ALLOWED_PROVIDERS:
        errors.append(f"unsupported provider: {provider}")

    env = str(spec["environment"])
    if env not in ALLOWED_ENVIRONMENTS:
        errors.append(f"unsupported environment: {env}")

    cipher = str(spec["cipher_suite"])
    if cipher not in ALLOWED_CIPHERS:
        errors.append(f"unsupported cipher_suite: {cipher}")

    if len(str(spec["source_cloud_region"])) < 3:
        errors.append("source_cloud_region must be at least 3 characters")
    if len(str(spec["target_cloud_region"])) < 3:
        errors.append("target_cloud_region must be at least 3 characters")

    peer_cnt = spec["peer_count"]
    if type(peer_cnt) is not int or peer_cnt < 2 or peer_cnt > 32:
        errors.append("peer_count must be an integer between 2 and 32")

    quorum_on = spec["quorum_peers_online"]
    if type(quorum_on) is not int or quorum_on < 1 or quorum_on > 32:
        errors.append("quorum_peers_online must be an integer between 1 and 32")

    phys_mtu = spec["physical_mtu"]
    if type(phys_mtu) is not int or phys_mtu < 1280 or phys_mtu > 9001:
        errors.append("physical_mtu must be an integer between 1280 and 9001")

    overhead = spec["encap_overhead_bytes"]
    if type(overhead) is not int or overhead < 20 or overhead > 256:
        errors.append("encap_overhead_bytes must be an integer between 20 and 256")

    for flag_key in ("key_rotation_healthy", "anti_replay_healthy"):
        if type(spec[flag_key]) is not bool:
            errors.append(f"{flag_key} must be a boolean")

    for int_key, lo, hi in (
        ("rekey_interval_sec", 10, 86400),
        ("max_rekey_interval_sec", 10, 86400),
        ("replay_window_size", 0, 1048576),
        ("min_replay_window_size", 64, 1048576),
    ):
        val = spec[int_key]
        if type(val) is not int or val < lo or val > hi:
            errors.append(f"{int_key} must be an integer between {lo} and {hi}")

    for num_key, lo, hi in (
        ("target_burst_gbps", 0.1, 1000.0),
        ("measured_burst_gbps", 0.0, 1000.0),
        ("max_rtt_ms", 0.1, 5000.0),
        ("measured_rtt_ms", 0.0, 5000.0),
    ):
        val = spec[num_key]
        if type(val) not in (int, float) or float(val) < lo or float(val) > hi:
            errors.append(f"{num_key} must be a number between {lo} and {hi}")

    if len(str(spec["owner_team"])) < 2:
        errors.append("owner_team must be at least 2 characters")

    return (len(errors) == 0), errors


def load_overlay_specs(root: Path) -> tuple[bool, list[dict[str, Any]], list[str]]:
    ov_dir = root / "overlays"
    issues: list[str] = []
    if not ov_dir.exists():
        return False, [], ["overlays/ directory missing"]

    files = sorted(ov_dir.glob("*.yaml"))
    if not files:
        return False, [], ["no YAML overlay specs found in overlays/"]

    specs: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for path in files:
        data = parse_flat_yaml(path.read_text(encoding="utf-8"))
        ok, errs = validate_overlay_spec(data)
        if not ok:
            issues.append(f"{path.stem}: {'; '.join(errs)}")
            continue
        oid = str(data["overlay_id"])
        if oid in seen_ids:
            issues.append(f"duplicate overlay_id: {oid}")
            continue
        seen_ids.add(oid)
        specs.append(data)

    return (len(issues) == 0), specs, issues


def compile_overlay_artifacts(root: Path) -> dict[str, Any]:
    ok, specs, issues = load_overlay_specs(root)
    if not ok:
        raise ValueError("; ".join(issues))

    results = evaluate_all_overlays(specs)
    gen_dir = root / "generated"
    unified_dir = gen_dir / "unified-reports"
    unified_dir.mkdir(parents=True, exist_ok=True)

    ledger = OverlayAuditLedger()
    passed_count = 0
    failed_count = 0
    written_files: list[str] = []
    junit_cases: list[str] = []
    summary_lines: list[str] = [
        "CROSS-CLOUD ENCRYPTED OVERLAY (WIREGUARD/IPSEC) FOR BURSTS — EXECUTION SUMMARY",
        "=" * 78,
    ]

    for res in results:
        if res.status == "PASS":
            passed_count += 1
        else:
            failed_count += 1

        prov_dir = gen_dir / res.provider
        prov_dir.mkdir(parents=True, exist_ok=True)
        out_path = prov_dir / f"{res.overlay_id}.json"
        payload = res.to_dict()
        out_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        written_files.append(str(out_path.relative_to(root)))
        ledger.append("evaluated_overlay_burst", res.overlay_id, payload)

        junit_cases.append(
            f'  <testcase classname="{res.provider}" name="{res.overlay_id}" time="{res.measured_rtt_ms / 1000.0:.4f}"/>'
        )
        summary_lines.append(
            f"[{res.status}] {res.overlay_id} ({res.provider}/{res.cipher_suite}) "
            f"{res.source_cloud_region}->{res.target_cloud_region} mtu={res.effective_mtu}B "
            f"burst={res.measured_burst_gbps}/{res.target_burst_gbps}Gbps rtt={res.measured_rtt_ms}/{res.max_rtt_ms}ms"
        )

    csv_path = unified_dir / "overlay-burst-matrix.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "overlay_id",
            "provider",
            "environment",
            "cipher_suite",
            "source_cloud_region",
            "target_cloud_region",
            "peer_count",
            "quorum_peers_online",
            "effective_mtu",
            "measured_burst_gbps",
            "target_burst_gbps",
            "measured_rtt_ms",
            "max_rtt_ms",
            "rekey_interval_sec",
            "replay_window_size",
            "status",
            "owner_team",
            "overlay_tags",
        ])
        for res in results:
            writer.writerow([
                res.overlay_id,
                res.provider,
                res.environment,
                res.cipher_suite,
                res.source_cloud_region,
                res.target_cloud_region,
                res.peer_count,
                res.quorum_peers_online,
                res.effective_mtu,
                res.measured_burst_gbps,
                res.target_burst_gbps,
                res.measured_rtt_ms,
                res.max_rtt_ms,
                res.rekey_interval_sec,
                res.replay_window_size,
                res.status,
                res.owner_team,
                "|".join(res.overlay_tags),
            ])

    junit_path = unified_dir / "overlay-burst-junit.xml"
    junit_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<testsuite name="cross-cloud-encrypted-overlay" tests="{len(results)}" failures="{failed_count}" errors="0">\n'
        + "\n".join(junit_cases)
        + "\n</testsuite>\n"
    )
    junit_path.write_text(junit_xml, encoding="utf-8")

    txt_path = unified_dir / "overlay-burst-summary.txt"
    summary_lines.append("-" * 78)
    summary_lines.append(f"TOTAL={len(results)} PASS={passed_count} FAIL={failed_count}")
    txt_path.write_text("\n".join(summary_lines) + "\n", encoding="utf-8")

    ledger_report = ledger.to_report()
    ledger_path = unified_dir / "overlay-audit-ledger.json"
    ledger_path.write_text(json.dumps(ledger_report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    return {
        "total_overlays": len(results),
        "passed_count": passed_count,
        "failed_count": failed_count,
        "chain_valid": ledger_report["chain_valid"],
        "head_hash": ledger_report["head_hash"],
        "matrix_csv": str(csv_path.relative_to(root)),
        "junit_xml": str(junit_path.relative_to(root)),
        "summary_txt": str(txt_path.relative_to(root)),
        "ledger_json": str(ledger_path.relative_to(root)),
        "compiled_overlay_files": written_files,
    }


def run_validate(root: Path) -> int:
    ok, specs, issues = load_overlay_specs(root)
    if not ok:
        for err in issues:
            print(f"x {err}")
        return 1
    for s in specs:
        eff_mtu = int(s["physical_mtu"]) - int(s["encap_overhead_bytes"])
        print(
            f"ok overlay {s['overlay_id']}: provider={s['provider']} cipher={s['cipher_suite']} "
            f"{s['source_cloud_region']}->{s['target_cloud_region']} eff_mtu={eff_mtu}B "
            f"burst={s['measured_burst_gbps']}/{s['target_burst_gbps']}Gbps"
        )
    return 0


def run_run(root: Path) -> int:
    ok, specs, issues = load_overlay_specs(root)
    if not ok:
        for err in issues:
            print(f"x {err}")
        return 1
    results = evaluate_all_overlays(specs)
    print(json.dumps({"results": [r.to_dict() for r in results]}, indent=2))
    return 0 if all(r.status == "PASS" for r in results) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="overlayctl")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    sub.add_parser("run")
    sub.add_parser("compile")
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parents[2]
    if args.cmd == "validate":
        return run_validate(root)
    if args.cmd == "run":
        return run_run(root)
    if args.cmd == "compile":
        try:
            summary = compile_overlay_artifacts(root)
        except ValueError as exc:
            print(f"x {exc}")
            return 1
        print(json.dumps(summary, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
