from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class OverlayBurstResult:
    overlay_id: str
    provider: str
    environment: str
    cipher_suite: str
    source_cloud_region: str
    target_cloud_region: str
    peer_count: int
    quorum_peers_online: int
    physical_mtu: int
    encap_overhead_bytes: int
    effective_mtu: int
    mtu_within_sla: bool
    target_burst_gbps: float
    measured_burst_gbps: float
    burst_within_sla: bool
    max_rtt_ms: float
    measured_rtt_ms: float
    rtt_within_sla: bool
    rekey_interval_sec: int
    max_rekey_interval_sec: int
    rekey_within_sla: bool
    replay_window_size: int
    min_replay_window_size: int
    replay_within_sla: bool
    key_rotation_healthy: bool
    anti_replay_healthy: bool
    quorum_healthy: bool
    status: str
    failure_reasons: list[str]
    overlay_tags: list[str]
    owner_team: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "overlay_id": self.overlay_id,
            "provider": self.provider,
            "environment": self.environment,
            "cipher_suite": self.cipher_suite,
            "source_cloud_region": self.source_cloud_region,
            "target_cloud_region": self.target_cloud_region,
            "peer_count": self.peer_count,
            "quorum_peers_online": self.quorum_peers_online,
            "physical_mtu": self.physical_mtu,
            "encap_overhead_bytes": self.encap_overhead_bytes,
            "effective_mtu": self.effective_mtu,
            "mtu_within_sla": self.mtu_within_sla,
            "target_burst_gbps": self.target_burst_gbps,
            "measured_burst_gbps": self.measured_burst_gbps,
            "burst_within_sla": self.burst_within_sla,
            "max_rtt_ms": self.max_rtt_ms,
            "measured_rtt_ms": self.measured_rtt_ms,
            "rtt_within_sla": self.rtt_within_sla,
            "rekey_interval_sec": self.rekey_interval_sec,
            "max_rekey_interval_sec": self.max_rekey_interval_sec,
            "rekey_within_sla": self.rekey_within_sla,
            "replay_window_size": self.replay_window_size,
            "min_replay_window_size": self.min_replay_window_size,
            "replay_within_sla": self.replay_within_sla,
            "key_rotation_healthy": self.key_rotation_healthy,
            "anti_replay_healthy": self.anti_replay_healthy,
            "quorum_healthy": self.quorum_healthy,
            "status": self.status,
            "failure_reasons": list(self.failure_reasons),
            "overlay_tags": list(self.overlay_tags),
            "owner_team": self.owner_team,
        }


def _derive_overlay_tags(
    spec: dict[str, Any],
    eff_mtu: int,
    mtu_ok: bool,
    burst_ok: bool,
    rtt_ok: bool,
    rekey_ok: bool,
    replay_ok: bool,
) -> list[str]:
    tags: list[str] = []
    if spec.get("environment") in ("prod", "burst-pool", "dr-failover"):
        tags.append("critical_burst_overlay")
    else:
        tags.append("nonprod_burst_overlay")
    if eff_mtu >= 1420:
        tags.append("jumbo_safe_mtu_1420plus")
    else:
        tags.append("constrained_mtu_sub1420")
    if (
        spec.get("key_rotation_healthy") is True
        and spec.get("anti_replay_healthy") is True
        and rekey_ok
        and replay_ok
    ):
        tags.append("crypto_rekey_replay_verified")
    if mtu_ok and burst_ok and rtt_ok:
        tags.append("burst_mtu_rtt_compliant")
    return tags


def evaluate_overlay_spec(spec: dict[str, Any]) -> OverlayBurstResult:
    """Evaluate effective MTU, burst throughput, RTT, key rotation, anti-replay window, and quorum."""
    phys_mtu = int(spec["physical_mtu"])
    overhead = int(spec["encap_overhead_bytes"])
    eff_mtu = phys_mtu - overhead

    target_gbps = float(spec["target_burst_gbps"])
    meas_gbps = float(spec["measured_burst_gbps"])
    max_rtt = float(spec["max_rtt_ms"])
    meas_rtt = float(spec["measured_rtt_ms"])
    rekey_sec = int(spec["rekey_interval_sec"])
    max_rekey_sec = int(spec["max_rekey_interval_sec"])
    replay_win = int(spec["replay_window_size"])
    min_replay_win = int(spec["min_replay_window_size"])
    peer_cnt = int(spec["peer_count"])
    quorum_on = int(spec["quorum_peers_online"])
    key_ok = bool(spec["key_rotation_healthy"])
    anti_replay_ok = bool(spec["anti_replay_healthy"])

    mtu_within_sla = eff_mtu >= 1360
    burst_within_sla = meas_gbps >= target_gbps
    rtt_within_sla = meas_rtt <= max_rtt
    rekey_within_sla = rekey_sec <= max_rekey_sec
    replay_within_sla = replay_win >= min_replay_win
    required_quorum = (peer_cnt // 2) + 1
    quorum_healthy = quorum_on >= required_quorum

    reasons: list[str] = []
    if not mtu_within_sla:
        reasons.append(f"effective MTU SLA violated: eff_mtu={eff_mtu}B < 1360B")
    if not burst_within_sla:
        reasons.append(f"burst throughput SLA violated: measured={meas_gbps}Gbps < target={target_gbps}Gbps")
    if not rtt_within_sla:
        reasons.append(f"RTT SLA violated: measured={meas_rtt}ms > max={max_rtt}ms")
    if not rekey_within_sla:
        reasons.append(f"rekey SLA violated: interval={rekey_sec}s > max={max_rekey_sec}s")
    if not replay_within_sla:
        reasons.append(f"anti-replay window violated: size={replay_win} < min={min_replay_win}")
    if not key_ok:
        reasons.append("key rotation health check failed")
    if not anti_replay_ok:
        reasons.append("anti-replay guard health check failed")
    if not quorum_healthy:
        reasons.append(f"peer quorum degraded: online={quorum_on} < required={required_quorum} of {peer_cnt}")

    passed = len(reasons) == 0
    status = "PASS" if passed else "FAIL"
    tags = _derive_overlay_tags(
        spec,
        eff_mtu,
        mtu_within_sla,
        burst_within_sla,
        rtt_within_sla,
        rekey_within_sla,
        replay_within_sla,
    )

    return OverlayBurstResult(
        overlay_id=str(spec["overlay_id"]),
        provider=str(spec["provider"]),
        environment=str(spec["environment"]),
        cipher_suite=str(spec["cipher_suite"]),
        source_cloud_region=str(spec["source_cloud_region"]),
        target_cloud_region=str(spec["target_cloud_region"]),
        peer_count=peer_cnt,
        quorum_peers_online=quorum_on,
        physical_mtu=phys_mtu,
        encap_overhead_bytes=overhead,
        effective_mtu=eff_mtu,
        mtu_within_sla=mtu_within_sla,
        target_burst_gbps=target_gbps,
        measured_burst_gbps=meas_gbps,
        burst_within_sla=burst_within_sla,
        max_rtt_ms=max_rtt,
        measured_rtt_ms=meas_rtt,
        rtt_within_sla=rtt_within_sla,
        rekey_interval_sec=rekey_sec,
        max_rekey_interval_sec=max_rekey_sec,
        rekey_within_sla=rekey_within_sla,
        replay_window_size=replay_win,
        min_replay_window_size=min_replay_win,
        replay_within_sla=replay_within_sla,
        key_rotation_healthy=key_ok,
        anti_replay_healthy=anti_replay_ok,
        quorum_healthy=quorum_healthy,
        status=status,
        failure_reasons=reasons,
        overlay_tags=tags,
        owner_team=str(spec["owner_team"]),
    )


def evaluate_all_overlays(specs: list[dict[str, Any]]) -> list[OverlayBurstResult]:
    results = [evaluate_overlay_spec(s) for s in specs]
    results.sort(key=lambda r: r.overlay_id)
    return results
