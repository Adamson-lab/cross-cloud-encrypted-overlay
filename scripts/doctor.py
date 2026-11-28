import json
from pathlib import Path
import sys


def run_doctor(root: Path) -> int:
    failures: list[str] = []
    cfg_path = root / "config" / "overlay_defaults.json"
    schema_path = root / "schema" / "overlay_burst.schema.json"
    ov_dir = root / "overlays"

    if not cfg_path.exists():
        failures.append("x missing config/overlay_defaults.json")
    else:
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            if "wireguard-overlay" not in cfg.get("allowed_providers", []):
                failures.append("x wireguard-overlay missing in allowed_providers")
        except Exception as exc:
            failures.append(f"x invalid json in config/overlay_defaults.json: {exc}")

    if not schema_path.exists():
        failures.append("x missing schema/overlay_burst.schema.json")
    else:
        try:
            json.loads(schema_path.read_text(encoding="utf-8"))
        except Exception as exc:
            failures.append(f"x invalid json in schema/overlay_burst.schema.json: {exc}")

    ov_files = sorted(ov_dir.glob("*.yaml")) if ov_dir.exists() else []
    if not ov_files:
        failures.append("x no YAML files found in overlays/")

    if failures:
        for f in failures:
            print(f)
        return 1

    print(f"ok overlay config, schema, and {len(ov_files)} burst overlay YAML files verified")
    return 0


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parents[1]
    sys.exit(run_doctor(repo_root))
