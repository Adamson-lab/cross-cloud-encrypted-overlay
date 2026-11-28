# Contributing

1. Add or update burst overlay YAML files under `overlays/*.yaml`.
2. Validate against `schema/overlay_burst.schema.json` and `config/overlay_defaults.json`.
3. Run `PYTHONPATH=src python3 -m overlayctl.cli validate`, `PYTHONPATH=src python3 -m overlayctl.cli compile`, and `python3 -m unittest discover -s tests -p "test_*.py" -v` before submitting a pull request.
