output "ipsec_ha_gateway_descriptor" {
  value = {
    gateway_pair  = var.gateway_pair
    replay_window = var.replay_window
    managed_by    = "overlayctl"
  }
}
