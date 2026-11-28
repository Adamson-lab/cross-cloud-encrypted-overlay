package main

import (
	"fmt"
)

type OverlayMtuCheck struct {
	OverlayID     string
	PhysicalMtu   int
	OverheadBytes int
	EffectiveMtu  int
	WithinSla     bool
}

func evaluateEffectiveMtu(id string, phys, overhead int) OverlayMtuCheck {
	eff := phys - overhead
	return OverlayMtuCheck{
		OverlayID:     id,
		PhysicalMtu:   phys,
		OverheadBytes: overhead,
		EffectiveMtu:  eff,
		WithinSla:     eff >= 1360,
	}
}

func main() {
	res := evaluateEffectiveMtu("ov-wg-gpu-001", 1500, 80)
	fmt.Printf("go_mtu_probe id=%s effective_mtu=%dB within_sla=%t\n",
		res.OverlayID, res.EffectiveMtu, res.WithinSla)
}
