gcloud auth application-default login
gcloud services enable container.googleapis.com --project="YOUR_PROJECT_ID"

terraform init
terraform plan -var="project_id=YOUR_PROJECT_ID" ##pivotal-keep-513920-k5
terraform apply -var="project_id=pivotal-keep-513920-k5"



gcloud container clusters get-credentials gke-3node-cluster --zone us-central1-a --project pivotal-keep-513920-k5

## creates mysql db
kubectl apply -f /root/argocd/backend_api/mysql-gke.yaml

## deploy order and refund api
kubectl apply -f /root/argocd/backend_api/order_refund/gke-orders-refunds.yaml

## deploy mcp
kubectl apply -f /root/argocd/backend_api/order_refund/mcp_server/gke-mcp-servers.yaml

