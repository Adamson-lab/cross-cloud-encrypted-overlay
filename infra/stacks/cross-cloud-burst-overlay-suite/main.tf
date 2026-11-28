terraform {
  required_version = ">= 1.6.0"
}

module "wg_mesh" {
  source     = "../../modules/wireguard-peer-mesh"
  mesh_id    = "wg-burst-mesh-prod"
  peer_count = 6
}

module "ipsec_ha" {
  source        = "../../modules/ipsec-ha-gateway"
  gateway_pair  = "aws-us-west-2-to-azure-westus2"
  replay_window = 4096
}

module "burst_ctrl" {
  source            = "../../modules/burst-capacity-controller"
  target_burst_gbps = 25.0
}

module "key_vault" {
  source             = "../../modules/key-rotation-vault"
  rekey_interval_sec = 120
}

module "evidence_sink" {
  source         = "../../modules/overlay-evidence-sink"
  retention_days = 365
}

output "cross_cloud_burst_overlay_topology" {
  value = {
    wireguard = module.wg_mesh.wireguard_peer_mesh_descriptor
    ipsec     = module.ipsec_ha.ipsec_ha_gateway_descriptor
    burst     = module.burst_ctrl.burst_capacity_controller_descriptor
    keys      = module.key_vault.key_rotation_vault_descriptor
    evidence  = module.evidence_sink.overlay_evidence_sink_descriptor
  }
}
