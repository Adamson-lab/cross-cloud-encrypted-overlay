from pathlib import Path
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ledger.overlay_chain import OverlayAuditLedger
from overlayctl.cli import (
    compile_overlay_artifacts,
    parse_flat_yaml,
    run_validate,
    validate_overlay_spec,
)
from overlayctl.evaluator import evaluate_all_overlays, evaluate_overlay_spec
from scripts.doctor import run_doctor


class TestCrossCloudEncryptedOverlay(unittest.TestCase):
    def test_validation_positive_and_negative_cases(self) -> None:
        valid = {
            "overlay_id": "ov-wg-test-001",
            "provider": "wireguard-overlay",
            "environment": "burst-pool",
            "cipher_suite": "CHACHA20_POLY1305",
            "source_cloud_region": "aws-us-east-1",
            "target_cloud_region": "gcp-us-central1",
            "peer_count": 6,
            "quorum_peers_online": 4,
            "physical_mtu": 1500,
            "encap_overhead_bytes": 80,
            "target_burst_gbps": 25.0,
            "measured_burst_gbps": 28.6,
            "max_rtt_ms": 25.0,
            "measured_rtt_ms": 14.2,
            "rekey_interval_sec": 120,
            "max_rekey_interval_sec": 180,
            "replay_window_size": 8192,
            "min_replay_window_size": 1024,
            "key_rotation_healthy": True,
            "anti_replay_healthy": True,
            "owner_team": "gpu-burst",
        }
        ok, errs = validate_overlay_spec(valid)
        self.assertTrue(ok, errs)

        invalid = {
            "overlay_id": "x",
            "provider": "unknown-provider",
            "environment": "lab",
            "cipher_suite": "RC4_MD5",
            "source_cloud_region": "a",
            "target_cloud_region": "b",
            "peer_count": 1,
            "quorum_peers_online": 0,
            "physical_mtu": 500,
            "encap_overhead_bytes": 5,
            "target_burst_gbps": -1.0,
            "measured_burst_gbps": -2.0,
            "max_rtt_ms": -5.0,
            "measured_rtt_ms": -1.0,
            "rekey_interval_sec": 1,
            "max_rekey_interval_sec": 1,
            "replay_window_size": -1,
            "min_replay_window_size": 1,
            "key_rotation_healthy": "yes",
            "anti_replay_healthy": 1,
            "owner_team": "a",
        }
        bad_ok, bad_errs = validate_overlay_spec(invalid)
        self.assertFalse(bad_ok)
        self.assertGreaterEqual(len(bad_errs), 12)

    def test_mtu_burst_rtt_rekey_replay_and_quorum_evaluation(self) -> None:
        healthy_spec = {
            "overlay_id": "ov-ok-001",
            "provider": "ipsec-esp-tunnel",
            "environment": "prod",
            "cipher_suite": "AES_256_GCM_256",
            "source_cloud_region": "aws-us-west-2",
            "target_cloud_region": "azure-westus2",
            "peer_count": 4,
            "quorum_peers_online": 4,
            "physical_mtu": 1500,
            "encap_overhead_bytes": 74,
            "target_burst_gbps": 30.0,
            "measured_burst_gbps": 33.1,
            "max_rtt_ms": 18.0,
            "measured_rtt_ms": 9.6,
            "rekey_interval_sec": 1800,
            "max_rekey_interval_sec": 3600,
            "replay_window_size": 4096,
            "min_replay_window_size": 512,
            "key_rotation_healthy": True,
            "anti_replay_healthy": True,
            "owner_team": "core-tunnels",
        }
        res_ok = evaluate_overlay_spec(healthy_spec)
        self.assertEqual(res_ok.status, "PASS")
        self.assertEqual(res_ok.effective_mtu, 1426)

        broken_spec = {
            "overlay_id": "ov-fail-001",
            "provider": "hybrid-burst-fabric",
            "environment": "burst-pool",
            "cipher_suite": "CHACHA20_POLY1305",
            "source_cloud_region": "aws-us-east-1",
            "target_cloud_region": "gcp-us-east1",
            "peer_count": 6,
            "quorum_peers_online": 1,
            "physical_mtu": 1400,
            "encap_overhead_bytes": 120,
            "target_burst_gbps": 50.0,
            "measured_burst_gbps": 12.0,
            "max_rtt_ms": 15.0,
            "measured_rtt_ms": 42.0,
            "rekey_interval_sec": 300,
            "max_rekey_interval_sec": 120,
            "replay_window_size": 128,
            "min_replay_window_size": 1024,
            "key_rotation_healthy": False,
            "anti_replay_healthy": False,
            "owner_team": "ai-burst-fabric",
        }
        res_bad = evaluate_overlay_spec(broken_spec)
        self.assertEqual(res_bad.status, "FAIL")
        self.assertFalse(res_bad.mtu_within_sla)
        self.assertFalse(res_bad.burst_within_sla)
        self.assertFalse(res_bad.rtt_within_sla)
        self.assertFalse(res_bad.rekey_within_sla)
        self.assertFalse(res_bad.replay_within_sla)
        self.assertFalse(res_bad.quorum_healthy)

    def test_compile_and_ledger_tamper(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "overlays").mkdir()
            (root / "overlays" / "o1.yaml").write_text(
                "overlay_id: ov-tmp-001\n"
                "provider: wireguard-overlay\n"
                "environment: burst-pool\n"
                "cipher_suite: CHACHA20_POLY1305\n"
                "source_cloud_region: aws-us-east-1\n"
                "target_cloud_region: gcp-us-central1\n"
                "peer_count: 4\n"
                "quorum_peers_online: 3\n"
                "physical_mtu: 1500\n"
                "encap_overhead_bytes: 80\n"
                "target_burst_gbps: 20.0\n"
                "measured_burst_gbps: 24.0\n"
                "max_rtt_ms: 25.0\n"
                "measured_rtt_ms: 12.0\n"
                "rekey_interval_sec: 120\n"
                "max_rekey_interval_sec: 180\n"
                "replay_window_size: 4096\n"
                "min_replay_window_size: 512\n"
                "key_rotation_healthy: true\n"
                "anti_replay_healthy: true\n"
                "owner_team: gpu-burst\n",
                encoding="utf-8",
            )
            summary = compile_overlay_artifacts(root)
            self.assertEqual(summary["total_overlays"], 1)
            self.assertEqual(summary["passed_count"], 1)
            self.assertTrue(summary["chain_valid"])
            self.assertTrue((root / summary["matrix_csv"]).exists())
            self.assertTrue((root / summary["junit_xml"]).exists())
            self.assertTrue((root / summary["summary_txt"]).exists())
            junit_text = (root / summary["junit_xml"]).read_text(encoding="utf-8")
            self.assertIn('tests="1" failures="0"', junit_text)

        ledger = OverlayAuditLedger()
        ledger.append("evaluated_overlay_burst", "ov-tmp-001", {"status": "PASS"})
        self.assertTrue(ledger.verify()[0])

        ledger._entries[0] = ledger._entries[0].__class__(
            seq=1,
            prev_hash="0" * 64,
            operation="evaluated_overlay_burst",
            overlay_id="ov-tmp-001",
            payload_json='{"status":"FAIL"}',
            entry_hash=ledger._entries[0].entry_hash,
        )
        ok, _ = ledger.verify()
        self.assertFalse(ok)

    def test_doctor_validate_and_bench(self) -> None:
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(run_doctor(root), 0)
        self.assertEqual(run_validate(root), 0)
        parsed = parse_flat_yaml("key_rotation_healthy: true\npeer_count: 6\nphysical_mtu: 1500\n")
        self.assertEqual(parsed, {"key_rotation_healthy": True, "peer_count": 6, "physical_mtu": 1500})

        sample = {
            "overlay_id": "ov-bench-001",
            "provider": "wireguard-overlay",
            "environment": "burst-pool",
            "cipher_suite": "CHACHA20_POLY1305",
            "source_cloud_region": "aws-us-east-1",
            "target_cloud_region": "gcp-us-central1",
            "peer_count": 6,
            "quorum_peers_online": 4,
            "physical_mtu": 1500,
            "encap_overhead_bytes": 80,
            "target_burst_gbps": 25.0,
            "measured_burst_gbps": 28.6,
            "max_rtt_ms": 25.0,
            "measured_rtt_ms": 14.2,
            "rekey_interval_sec": 120,
            "max_rekey_interval_sec": 180,
            "replay_window_size": 8192,
            "min_replay_window_size": 1024,
            "key_rotation_healthy": True,
            "anti_replay_healthy": True,
            "owner_team": "gpu-burst",
        }
        iters = 1000
        t0 = time.perf_counter()
        for _ in range(iters):
            out = evaluate_all_overlays([sample])
            self.assertEqual(out[0].status, "PASS")
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        print(f"BENCH evaluate_all_overlays ({iters} ops): {elapsed_ms:.2f} ms ({(elapsed_ms / iters) * 1000:.2f} us/op)")


if __name__ == "__main__":
    unittest.main()
