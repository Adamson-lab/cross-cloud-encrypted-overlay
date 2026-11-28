# Cross-Cloud Encrypted Overlay (WireGuard/IPsec) for Bursts

Declarative Cross-Cloud Encrypted Overlay (WireGuard/IPsec) for Bursts across WireGuard (`wireguard-overlay`), IPsec ESP-GCM (`ipsec-esp-tunnel`), hybrid burst pools (`hybrid-burst-fabric`), and key-rotation quorum (`key-rotation-quorum`), featuring strict schema and cipher/peer/MTU bounds validation, effective MTU, burst throughput, RTT, key rotation interval, anti-replay window, and peer quorum evaluation, JSON/CSV/JUnit XML/TXT reporting, SHA-256 audit ledger chaining, Terraform modules, OPA Rego guardrails, and implementations across 6 programming languages (Python, Go, Rust, TypeScript, PowerShell, and Bash).

Built and tested on Python 3.11+ (3.12 in container).

## 1. Executive summary

Cross-cloud burst overlays fail under load when encapsulation overhead drops effective MTU below path budgets, burst throughput falls short of target Gbps, RTT drifts past SLA ceilings, key rotation intervals lag, anti-replay windows under-size burst packet bursts, or peer quorum degrades. This repository implements a deterministic overlay control plane (`overlayctl`) where every encrypted burst overlay is declared as YAML under `overlays/*.yaml`, validated against JSON Schema and cryptographic/MTU/peer bounds, evaluated across throughput, RTT, MTU, rekey, anti-replay, and quorum gates, exported as provider JSONs, a unified CSV matrix, JUnit XML, and summary text, and chained into a tamper-evident SHA-256 ledger.

## 2. Business context

| Item | Statement |
| --- | --- |
| Problem | Unverified MTU overhead, burst Gbps capacity, RTT, key rotation, anti-replay window, and peer quorum across cross-cloud WireGuard/IPsec overlays |
| Stakeholders | Cloud network & security architects, SRE/platform engineers, burst compute/data teams, CI/CD release owners |
| Drivers | Repeatable burst overlay specs in Git, explicit MTU/Gbps/RTT/rekey/replay/quorum checks, JUnit + SHA-256 auditability |
| Constraints | Full validation, evaluation, compilation, doctor checks, and unit/benchmark tests execute offline with zero cloud credentials |
| Validation scope | Schema & cipher/peer/MTU validation, MTU/burst/RTT/rekey/replay/quorum evaluation, JUnit/CSV/TXT/JSON compilation, ledger tamper detection, and unit tests |

## 3. Architecture at a glance

### 1. Cross-Cloud Burst Overlay Fabric (Block View)

```mermaid
block-beta
  columns 3
  block:SRC_CLOUD["Source Cloud Peers"]:1
    WG_SRC["WireGuard UDP 51820\nChaCha20-Poly1305"]
    IPS_SRC["IPsec ESP UDP 4500\nAES-256-GCM"]
  end
  block:OVERLAY_CORE["Encrypted Burst Engine"]:1
    MTU_GATE["Effective MTU >= 1360B\n& Burst Gbps Gate"]
    LEDGER["SHA-256 Audit Ledger\nTamper-Evident Chain"]
  end
  block:DST_CLOUD["Burst Target Peers"]:1
    WG_DST["WireGuard Peer Ring\n120s Session Rekey"]
    IPS_DST["IPsec HA Gateway\nAnti-Replay Window"]
  end
  WG_SRC --> MTU_GATE
  IPS_SRC --> MTU_GATE
  MTU_GATE --> LEDGER
  LEDGER --> WG_DST
  LEDGER --> IPS_DST
```

### 2. Overlay Tunnel & Burst Lifecycle State Machine

```mermaid
stateDiagram-v2
    [*] --> StandbyTunnel
    StandbyTunnel --> KeyHandshake : Burst Capacity Requested
    KeyHandshake --> BurstActive : MTU, Gbps, RTT & Quorum OK
    BurstActive --> RekeyRotation : Rekey Interval Reached
    RekeyRotation --> BurstActive : Ephemeral Key Committed
    BurstActive --> DegradedFailover : RTT or Peer Quorum Breach
    DegradedFailover --> BurstActive : Quorum Restored
    BurstActive --> DrainingTunnel : Burst Window Completed
    DrainingTunnel --> StandbyTunnel : Sessions Closed & Logged
```

### 3. Burst Handshake & SHA-256 Ledger Sequence

```mermaid
sequenceDiagram
    autonumber
    participant Burst as Burst Orchestrator
    participant Gate as MTU & Quorum Validator
    participant Tunnel as WireGuard / IPsec Mesh
    participant Ledger as SHA-256 Audit Ledger

    Burst->>Gate: Submit overlay burst YAML spec
    Gate-->>Burst: Verify MTU, Gbps, RTT, rekey & replay
    Burst->>Tunnel: Provision burst peers & session keys
    Tunnel-->>Burst: Report measured Gbps & RTT
    Burst->>Ledger: Append canonical SHA-256 chain entry
```

### 4. Encapsulated Burst Packet Layout

```mermaid
packet-beta
    0-15: "Outer UDP Source Port"
    16-31: "Outer UDP Dest Port (51820 / 4500)"
    32-63: "WireGuard Receiver Index / ESP SPI"
    64-95: "Nonce Counter / Anti-Replay Seq"
    96-127: "Encrypted Burst Payload + Auth Tag"
```

### 5. Spec Validation, Compilation & Verification Pipeline

```mermaid
flowchart TB
    Specs["12 overlays/*.yaml Specs"] --> Val["overlayctl.cli validate"]
    Val --> Eval["MTU, Burst Gbps, RTT, Rekey & Replay Engine"]
    Eval --> Comp["overlayctl.cli compile"]
    Comp --> JSON["Provider JSONs"]
    Comp --> CSV["CSV Matrix & JUnit XML"]
    Comp --> TXT["Summary TXT & SHA-256 Ledger"]
```

All 45 unique Mermaid diagrams (5 core views above plus 40 specialized diagrams) are stored under `diagrams/` (`diagrams/wireguard-and-ipsec-data-plane/`, `diagrams/burst-autoscaling-control-plane/`, `diagrams/key-rotation-and-anti-replay/`, `diagrams/mtu-and-ecmp-steering/`, and `diagrams/audit-ledger-and-gamedays/`).

## 4. Key design decisions

| Decision | Choice | Rejected alternative |
| --- | --- | --- |
| Declarative YAML overlay specs | Store burst tunnel & SLA specs in `overlays/*.yaml` with strict schema & cipher/peer validation | Manual CLI tunnel setup without repeatable SLA or quorum checks |
| MTU, burst Gbps & RTT gates | Fail specs when effective MTU (`physical_mtu - encap_overhead_bytes`) < 1360B, measured Gbps < target, or RTT > max | Ignoring encapsulation overhead or burst throughput shortfalls |
| Rekey, anti-replay & quorum gates | Fail specs when rekey interval or anti-replay window breaches limits, crypto flags fail, or quorum is below majority | Running encrypted burst tunnels without replay or quorum checks |
| Multi-format reporting + SHA-256 ledger | Export provider JSONs, CSV matrix, JUnit XML, summary TXT, and a chained SHA-256 ledger | Console-only output without CI XML or tamper evidence |

## 5. Scope

- In scope: YAML burst overlay parsing, schema and cipher/peer (`2..32`) / MTU / SLA validation, MTU/burst/RTT/rekey/replay/quorum evaluation, provider JSON / CSV / JUnit XML / summary TXT compilation, SHA-256 ledger chaining and tamper verification, 5 Terraform modules + stack, OPA Rego guardrails, GitHub Actions CI workflow, 6 programming languages, 45 Mermaid diagram files under `diagrams/`, and 54 Markdown documents under `docs/`.
- Out of scope: live cloud VPC/VNet/VCN firewall or tunnel mutations, real packet capture injection, or external telemetry ingestion.

## 6. Technology stack (6 programming languages)

| Language / Component | Location | Responsibility |
| --- | --- | --- |
| Python 3.11+ | `src/overlayctl/`, `ledger/`, `scripts/`, `tests/` | Core CLI (`validate`, `run`, `compile`), MTU/burst/RTT/rekey/replay/quorum evaluator, JUnit/CSV/TXT/JSON exporter, SHA-256 ledger, and unit/benchmark tests |
| Go | `src/go_mtu_probe/mtu_probe.go` | Effective MTU calculation and 1360B threshold evaluator |
| Rust | `src/rust_replay_guard/replay_guard.rs` | Anti-replay window threshold checker |
| TypeScript | `src/ts_burst_planner/burst_planner.ts` | Burst Gbps and RTT headroom calculator |
| PowerShell | `scripts/verify_overlay_windows.ps1` | Automated Windows validation, run, compile, doctor, and unit test runner |
| Bash | `scripts/run_polyglot_overlay.sh` | POSIX verification runner across Python and optional Go/Rust/Node toolchains |

## 7. Quick start (zero cloud accounts or live APIs needed)

```bash
git clone https://github.com/Adamson-lab/cross-cloud-encrypted-overlay && cd cross-cloud-encrypted-overlay
PYTHONPATH=src python3 -m overlayctl.cli validate
PYTHONPATH=src python3 -m overlayctl.cli run
PYTHONPATH=src python3 -m overlayctl.cli compile
python3 scripts/doctor.py
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 8. Repository map

| Path | Content |
| --- | --- |
| `overlays/` | 12 declarative YAML burst overlay specs across WireGuard, IPsec ESP-GCM, hybrid burst pools, and key-rotation quorum |
| `src/overlayctl/` | Python CLI (`cli.py`) and MTU/burst/RTT/rekey/replay/quorum evaluator (`evaluator.py`) |
| `src/go_mtu_probe/`, `src/rust_replay_guard/`, `src/ts_burst_planner/` | Go, Rust, and TypeScript MTU, replay window, and burst headroom modules |
| `ledger/` | Tamper-evident SHA-256 hash chain (`OverlayAuditLedger`) |
| `generated/` | Provider-grouped JSON overlay results plus `unified-reports/` (`overlay-burst-matrix.csv`, `overlay-burst-junit.xml`, `overlay-burst-summary.txt`, `overlay-audit-ledger.json`) |
| `infra/modules/`, `infra/stacks/` | 5 Terraform modules (`wireguard-peer-mesh`, `ipsec-ha-gateway`, `burst-capacity-controller`, `key-rotation-vault`, `overlay-evidence-sink`) and burst overlay stack |
| `policies/`, `schema/`, `config/`, `templates/` | OPA Rego guardrails, JSON Schema, system defaults, and JUnit template |
| `scripts/`, `.github/workflows/` | Doctor preflight, evidence collector, Windows PowerShell & Bash runners, and GitHub Actions CI |
| `diagrams/`, `docs/` | 45 unique Mermaid `.mmd` diagrams across 5 subdirectories and 54 docs across 9 subdirectories |
| `tests/`, `benchmarks/` | Unit, SLA/rekey/replay/quorum failure, ledger tamper, and benchmark tests |

## 9. Validation status

| Check | Status | Notes |
| --- | --- | --- |
| Schema, cipher/peer/MTU bounds & burst overlay validation | Tested | Verified via `PYTHONPATH=src python3 -m overlayctl.cli validate` and `tests/test_overlayctl.py` |
| MTU, burst Gbps, RTT, rekey, anti-replay & quorum evaluation + JUnit/CSV/TXT/JSON export | Tested | Verified via `PYTHONPATH=src python3 -m overlayctl.cli compile` |
| SHA-256 audit ledger tamper detection | Tested | Verified via `tests/test_overlayctl.py` |
| Live `terraform validate` / `opa eval` | Not run here | Requires optional `terraform` and `opa` binaries |

## 10. License

MIT — see `LICENSE`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, and `SECURITY.md`. Contact: `favouradamson803@gmail.com`.

## 11. Overlay Providers

- `wireguard-overlay`: WireGuard Noise_IK and ChaCha20-Poly1305 encrypted burst meshes.
- `ipsec-esp-tunnel`: IPsec IKEv2 / ESP-GCM high-availability cross-cloud tunnels.
- `hybrid-burst-fabric`: Multi-cloud autoscaled burst capacity pools across cloud regions.
- `key-rotation-quorum`: Ephemeral key rotation cadence and anti-replay window quorum verification.

## 12. Supported Ciphers & Environments

- Ciphers: `CHACHA20_POLY1305`, `AES_256_GCM_256`, `AES_128_GCM_128`, and `NOISE_IK_CHACHA20`.
- Environments: `prod`, `staging`, `dev`, `burst-pool`, and `dr-failover`.
- Peer count bounds: `2` to `32` peers per overlay specification.

## 13. Declarative Overlay Specification Schema (`schema/overlay_burst.schema.json`)

- Enforces 21 required keys (`overlay_id`, `provider`, `environment`, `cipher_suite`, `source_cloud_region`, `target_cloud_region`, `peer_count`, `quorum_peers_online`, `physical_mtu`, `encap_overhead_bytes`, `target_burst_gbps`, `measured_burst_gbps`, `max_rtt_ms`, `measured_rtt_ms`, `rekey_interval_sec`, `max_rekey_interval_sec`, `replay_window_size`, `min_replay_window_size`, `key_rotation_healthy`, `anti_replay_healthy`, `owner_team`) with `additionalProperties: false`.
- Rejects duplicate `overlay_id` entries, invalid enum values, non-boolean flags, or out-of-range numeric thresholds.

## 14. Effective MTU, Burst Throughput & RTT SLA Evaluation

- `effective_mtu`: `physical_mtu - encap_overhead_bytes`, requiring `effective_mtu >= 1360` bytes (`mtu_within_sla`).
- `burst_within_sla`: True when `measured_burst_gbps >= target_burst_gbps`.
- `rtt_within_sla`: True when `measured_rtt_ms <= max_rtt_ms`.

## 15. Key Rotation, Anti-Replay & Peer Quorum Guardrails

- Checks `rekey_interval_sec <= max_rekey_interval_sec` and `replay_window_size >= min_replay_window_size`.
- Requires `key_rotation_healthy == true`, `anti_replay_healthy == true`, and `quorum_peers_online >= (peer_count // 2) + 1`.

## 16. Compiled Artifacts & Reports (`generated/`)

- Per-provider JSON files written under `generated/<provider>/<overlay_id>.json` with deterministic sorted keys.
- Unified CSV matrix at `generated/unified-reports/overlay-burst-matrix.csv`.
- CI test report at `generated/unified-reports/overlay-burst-junit.xml`.
- Human-readable summary at `generated/unified-reports/overlay-burst-summary.txt`.
- Audit ledger report at `generated/unified-reports/overlay-audit-ledger.json`.

## 17. SHA-256 Tamper-Evident Audit Ledger (`ledger/overlay_chain.py`)

- Each ledger entry hashes `seq|prev_hash|operation|overlay_id|payload_json` using SHA-256, starting from `0` * 64 for sequence `1`.
- `OverlayAuditLedger.verify()` validates sequential numbering, previous hash chaining, and payload digests, returning `(False, ...)` if any entry is modified.

## 18. Terraform Modules & Enterprise Stack (`infra/`)

- `infra/modules/wireguard-peer-mesh`: Configures WireGuard burst mesh peer counts (`2..32`).
- `infra/modules/ipsec-ha-gateway`: Configures IPsec HA gateway pairs and anti-replay windows.
- `infra/modules/burst-capacity-controller`: Configures target burst throughput in Gbps.
- `infra/modules/key-rotation-vault`: Configures session key rotation intervals in seconds.
- `infra/modules/overlay-evidence-sink`: Enforces immutable retention (`retention_days >= 90`, default `365`).
- `infra/stacks/cross-cloud-burst-overlay-suite/main.tf`: Composes all 5 modules into a unified topology output.

## 19. OPA Rego Policy Guardrails (`policies/overlay_burst_guardrails.rego`)

- Defines `allow_overlay_spec` in `package overlay.burst` to verify provider, cipher suite, peer bounds (`2..32`), effective MTU (`>= 1360`), rekey/replay thresholds, and boolean health flags.

## 20. Polyglot Companion Modules (`src/go_mtu_probe`, `src/rust_replay_guard`, `src/ts_burst_planner`)

- Go (`mtu_probe.go`): Computes effective MTU (`physical_mtu - overhead`) and checks `>= 1360B`.
- Rust (`replay_guard.rs`): Checks whether `replay_window` meets `min_window`.
- TypeScript (`burst_planner.ts`): Computes burst Gbps headroom and RTT headroom across overlay plans.

## 21. Operational & Forensic Scripts (`scripts/`)

- `scripts/doctor.py`: Verifies `config/overlay_defaults.json`, `schema/overlay_burst.schema.json`, and `overlays/*.yaml`.
- `scripts/collect_evidence.py`: Runs validation, artifact compilation, and unit tests, saving `evidence/latest-overlay-run.json`.
- `scripts/verify_overlay_windows.ps1`: Runs the full Python verification suite on Windows PowerShell.
- `scripts/run_polyglot_overlay.sh`: Runs Python checks plus optional Go, Rust, and Node checks on POSIX shells.

## 22. GitHub Actions CI/CD Workflow (`.github/workflows/overlay-burst-ci.yml`)

- Triggers on pushes to `main` and pull requests with least-privilege `contents: read` permissions.
- Runs `scripts/doctor.py`, `overlayctl.cli validate`, `overlayctl.cli compile`, and `unittest discover`.

## 23. Documentation Suite (`docs/` — 54 Files Across 9 Directories)

- Organized across `01-architecture`, `02-wireguard-noise-and-chacha20`, `03-ipsec-esp-gcm-and-ikev2`, `04-burst-capacity-and-autoscaling`, `05-mtu-encap-and-pmtud`, `06-key-rotation-and-anti-replay`, `07-security-and-rego-guardrails`, `08-polyglot-probes-and-benchmarks`, and `09-operations-and-gamedays` (6 guides per directory).

## 24. Diagram Suite (`diagrams/` — 45 Files Across 5 Directories)

- Organized across `wireguard-and-ipsec-data-plane`, `burst-autoscaling-control-plane`, `key-rotation-and-anti-replay`, `mtu-and-ecmp-steering`, and `audit-ledger-and-gamedays` (each `README.md` diagram is also saved as a `.mmd` file).

## 25. Testing & Performance Benchmarks (`tests/test_overlayctl.py`)

- Covers positive/negative validation, effective MTU/burst Gbps/RTT/rekey/replay/quorum checks, artifact compilation, SHA-256 ledger tamper detection, and 1,000-iteration evaluation throughput benchmarks.
