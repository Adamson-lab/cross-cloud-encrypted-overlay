# Cross-Cloud Encrypted Overlay Architecture Overview

Explains how declarative burst overlay specifications in `overlays/*.yaml` are validated, evaluated for effective MTU, burst Gbps, RTT, key rotation interval, anti-replay window, and peer quorum, exported as JSON/CSV/JUnit/TXT reports, and chained into a SHA-256 ledger.

## Operational Reference

- Burst overlay specifications live in `overlays/*.yaml` and are checked against `schema/overlay_burst.schema.json`.
- Default thresholds and allowlists live in `config/overlay_defaults.json`.
- Run `PYTHONPATH=src python3 -m overlayctl.cli validate`, `PYTHONPATH=src python3 -m overlayctl.cli compile`, and `python3 -m unittest discover -s tests -p "test_*.py" -v` to verify.
