# Four Overlay Providers and Approved Ciphers

Covers `wireguard-overlay`, `ipsec-esp-tunnel`, `hybrid-burst-fabric`, and `key-rotation-quorum` alongside `CHACHA20_POLY1305`, `AES_256_GCM_256`, `AES_128_GCM_128`, and `NOISE_IK_CHACHA20`.

## Operational Reference

- Burst overlay specifications live in `overlays/*.yaml` and are checked against `schema/overlay_burst.schema.json`.
- Default thresholds and allowlists live in `config/overlay_defaults.json`.
- Run `PYTHONPATH=src python3 -m overlayctl.cli validate`, `PYTHONPATH=src python3 -m overlayctl.cli compile`, and `python3 -m unittest discover -s tests -p "test_*.py" -v` to verify.
