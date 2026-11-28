output "key_rotation_vault_descriptor" {
  value = {
    rekey_interval_sec = var.rekey_interval_sec
    ephemeral_keys     = true
  }
}
