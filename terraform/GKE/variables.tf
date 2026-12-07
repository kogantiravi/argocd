variable "project_id" {
  type        = string
  description = "Google Cloud project ID"
}

variable "region" {
  type        = string
  description = "GCP region for the cluster and resources"
  default     = "us-central1-a"
}

variable "cluster_name" {
  type        = string
  description = "Name of the GKE cluster"
  default     = "gke-3node-cluster"
}

variable "node_count" {
  type        = number
  description = "Number of nodes (per zone if regional, total if zonal)"
  default     = 3
}

variable "machine_type" {
  type        = string
  description = "Compute Engine machine type for GKE nodes"
  default     = "e2-medium"
}
