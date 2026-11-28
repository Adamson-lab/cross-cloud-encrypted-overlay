output "wireguard_peer_mesh_descriptor" {
  value = {
    mesh_id    = var.mesh_id
    peer_count = var.peer_count
    managed_by = "overlayctl"
  }
}
