#!/usr/bin/env bash
cd /argocd/terraform/GKE/
terraform destroy -auto-approve -var="project_id=pivotal-keep-513920-k5"
shutdown -h now
