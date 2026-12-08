This creates order and refund api and has yaml file to deploy to k8


docker build and push:


# 1. Build image locally
docker build -t orders-refunds-api:v1.0.0 .

# 2. Tag and push to Google Artifact Registry

#!/usr/bin/env bash
set -euo pipefail

IMAGE_NAME="orders-refunds-api"
VERSION="1.0.0"

REPO_BASE="us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo"
IMAGE_URI_VERSIONED="${REPO_BASE}/${IMAGE_NAME}:${VERSION}"
IMAGE_URI_LATEST="${REPO_BASE}/${IMAGE_NAME}:latest"

# Build local image (ensure --platform linux/amd64 if building on Apple Silicon for standard GKE x86_64 nodes)
docker build --platform linux/amd64 -t "${IMAGE_NAME}:${VERSION}" .

# Authenticate Docker with Artifact Registry
gcloud auth configure-docker us-central1-docker.pkg.dev --quiet

# Tag and push both versioned and latest images
docker tag "${IMAGE_NAME}:${VERSION}" "${IMAGE_URI_VERSIONED}"
docker tag "${IMAGE_NAME}:${VERSION}" "${IMAGE_URI_LATEST}"

docker push "${IMAGE_URI_VERSIONED}"
docker push "${IMAGE_URI_LATEST}"
