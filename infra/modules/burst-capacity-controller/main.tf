output "burst_capacity_controller_descriptor" {
  value = {
    target_burst_gbps = var.target_burst_gbps
    autoscale_enabled = true
  }
}
