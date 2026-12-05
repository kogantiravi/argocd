gcloud auth application-default login
gcloud services enable container.googleapis.com --project="YOUR_PROJECT_ID"

terraform init
terraform plan -var="project_id=YOUR_PROJECT_ID"
terraform apply -var="project_id=YOUR_PROJECT_ID"
