package overlay.burst

import rego.v1

default allow_overlay_spec := false

allow_overlay_spec if {
	input.provider in {
		"wireguard-overlay",
		"ipsec-esp-tunnel",
		"hybrid-burst-fabric",
		"key-rotation-quorum"
	}
	input.cipher_suite in {
		"CHACHA20_POLY1305",
		"AES_256_GCM_256",
		"AES_128_GCM_128",
		"NOISE_IK_CHACHA20"
	}
	input.peer_count >= 2
	input.peer_count <= 32
	input.quorum_peers_online >= 1
	(input.physical_mtu - input.encap_overhead_bytes) >= 1360
	input.rekey_interval_sec <= input.max_rekey_interval_sec
	input.replay_window_size >= input.min_replay_window_size
	is_boolean(input.key_rotation_healthy)
	is_boolean(input.anti_replay_healthy)
}
