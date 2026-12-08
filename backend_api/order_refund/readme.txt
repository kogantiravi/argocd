This creates order and refund api and has yaml file to deploy to k8


docker build and push:


# 1. Build image locally
docker build -t orders-refunds-api:v1.0.0 .

# 2. Tag and push to Google Artifact Registry
# Replace REGION, PROJECT_ID, and REPO with your values
docker tag orders-refunds-api:v1.0.0 REGION-docker.pkg.dev/PROJECT_ID/REPO/orders-refunds-api:v1.0.0
docker push REGION-docker.pkg.dev/PROJECT_ID/REPO/orders-refunds-api:v1.0.0
