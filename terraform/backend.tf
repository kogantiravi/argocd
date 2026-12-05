terraform {
  required_version = ">= 1.5.0"

  backend "gcs" {
    bucket = "ravi_bucket_gcs"
    prefix = "gke/cluster"
  }

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}
