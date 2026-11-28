export interface BurstOverlayPlan {
  overlayId: string;
  targetBurstGbps: number;
  measuredBurstGbps: number;
  maxRttMs: number;
  measuredRttMs: number;
}

export function evaluateBurstPlan(plans: BurstOverlayPlan[]) {
  return plans.map((p) => ({
    overlayId: p.overlayId,
    burstHeadroomGbps: Number((p.measuredBurstGbps - p.targetBurstGbps).toFixed(2)),
    rttHeadroomMs: Number((p.maxRttMs - p.measuredRttMs).toFixed(2)),
    readyForBurst: p.measuredBurstGbps >= p.targetBurstGbps && p.measuredRttMs <= p.maxRttMs,
  }));
}

const sample: BurstOverlayPlan[] = [
  {
    overlayId: "ov-wg-gpu-001",
    targetBurstGbps: 25.0,
    measuredBurstGbps: 28.6,
    maxRttMs: 25.0,
    measuredRttMs: 14.2,
  },
  {
    overlayId: "ov-hyb-ai-007",
    targetBurstGbps: 45.0,
    measuredBurstGbps: 51.2,
    maxRttMs: 20.0,
    measuredRttMs: 10.9,
  },
];

for (const row of evaluateBurstPlan(sample)) {
  console.log(
    `ts_burst_planner id=${row.overlayId} ready=${row.readyForBurst} burst_headroom=${row.burstHeadroomGbps}Gbps rtt_headroom=${row.rttHeadroomMs}ms`
  );
}
