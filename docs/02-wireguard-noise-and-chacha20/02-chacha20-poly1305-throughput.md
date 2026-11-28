# ChaCha20-Poly1305 Throughput Characteristics

Analyzes software/SIMD encryption throughput and constant-time authentication for high-rate burst traffic.

## Operational Reference

- Burst overlay specifications live in `overlays/*.yaml` and are checked against `schema/overlay_burst.schema.json`.
- Default thresholds and allowlists live in `config/overlay_defaults.json`.
- Run `PYTHONPATH=src python3 -m overlayctl.cli validate`, `PYTHONPATH=src python3 -m overlayctl.cli compile`, and `python3 -m unittest discover -s tests -p "test_*.py" -v` to verify.
