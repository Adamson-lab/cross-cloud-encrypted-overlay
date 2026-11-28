# Multi-Format Overlay Reporting

Covers per-provider JSON files, `overlay-burst-matrix.csv`, `overlay-burst-junit.xml`, `overlay-burst-summary.txt`, and `overlay-audit-ledger.json`.

## Operational Reference

- Burst overlay specifications live in `overlays/*.yaml` and are checked against `schema/overlay_burst.schema.json`.
- Default thresholds and allowlists live in `config/overlay_defaults.json`.
- Run `PYTHONPATH=src python3 -m overlayctl.cli validate`, `PYTHONPATH=src python3 -m overlayctl.cli compile`, and `python3 -m unittest discover -s tests -p "test_*.py" -v` to verify.
