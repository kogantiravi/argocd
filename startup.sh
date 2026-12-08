#!/usr/bin/env bash
cd ~/argocd/terraform/GKE
terraform apply -var="project_id=pivotal-keep-513920-k5" -auto-approve
gcloud container clusters get-credentials gke-3node-cluster --region us-central1-a --project pivotal-keep-513920-k5
kubectl apply -f /root/argocd/backend_api/mysql-gke.yaml
kubectl get nodes
sleep 2
kubectl get pods
