variable "gateway_pair" {
  type        = string
  description = "Cross-cloud IPsec ESP-GCM high-availability tunnel pair"
}

variable "replay_window" {
  type        = number
  description = "Anti-replay sliding window packet count"
  default     = 4096
}
