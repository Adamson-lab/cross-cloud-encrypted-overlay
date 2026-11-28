output "overlay_evidence_sink_descriptor" {
  value = {
    retention_days = var.retention_days
    immutable_log  = true
  }
}
