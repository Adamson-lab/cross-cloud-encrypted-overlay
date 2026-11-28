variable "mesh_id" {
  type        = string
  description = "WireGuard Noise_IK cross-cloud burst mesh identifier"
}

variable "peer_count" {
  type        = number
  description = "Number of WireGuard peers in the cross-cloud burst mesh"
  default     = 6
  validation {
    condition     = var.peer_count >= 2 && var.peer_count <= 32
    error_message = "peer_count must be between 2 and 32."
  }
}
