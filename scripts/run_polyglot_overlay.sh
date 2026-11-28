#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"

python3 -m overlayctl.cli validate
python3 -m overlayctl.cli compile
python3 scripts/doctor.py
python3 -m unittest discover -s tests -p "test_*.py" -v

if command -v go >/dev/null 2>&1; then
  go run src/go_mtu_probe/mtu_probe.go || true
fi
if command -v rustc >/dev/null 2>&1; then
  rustc src/rust_replay_guard/replay_guard.rs -o /tmp/replay_guard && /tmp/replay_guard && rm -f /tmp/replay_guard
fi
if command -v node >/dev/null 2>&1; then
  node --experimental-strip-types src/ts_burst_planner/burst_planner.ts || true
fi
