# MTU, Burst Gbps, RTT, Rekey & Anti-Replay Evaluator

Details how `src/overlayctl/evaluator.py` evaluates `effective_mtu`, `measured_burst_gbps`, `measured_rtt_ms`, `rekey_interval_sec`, `replay_window_size`, `key_rotation_healthy`, `anti_replay_healthy`, and quorum.

## Operational Reference

- Burst overlay specifications live in `overlays/*.yaml` and are checked against `schema/overlay_burst.schema.json`.
- Default thresholds and allowlists live in `config/overlay_defaults.json`.
- Run `PYTHONPATH=src python3 -m overlayctl.cli validate`, `PYTHONPATH=src python3 -m overlayctl.cli compile`, and `python3 -m unittest discover -s tests -p "test_*.py" -v` to verify.
