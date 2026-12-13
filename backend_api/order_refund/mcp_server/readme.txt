# 1. Build image locally
docker build -f Dockerfile_orders -t orders-mcp:v1.0.0 .
docker build -f Dockerfile_refund -t refund-mcp:v1.0.0 .

#!/usr/bin/env bash
set -euo pipefail

REPO_BASE="us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo"
VERSION="v1.0.0"

gcloud auth configure-docker us-central1-docker.pkg.dev --quiet

for svc in orders-mcp refunds-mcp; do
  IMAGE_URI_VERSIONED="${REPO_BASE}/${svc}:${VERSION}"
  IMAGE_URI_LATEST="${REPO_BASE}/${svc}:latest"

  docker build --platform linux/amd64 -t "${svc}:${VERSION}" .
  docker tag "${svc}:${VERSION}" "${IMAGE_URI_VERSIONED}"
  docker tag "${svc}:${VERSION}" "${IMAGE_URI_LATEST}"

  docker push "${IMAGE_URI_VERSIONED}"
  docker push "${IMAGE_URI_LATEST}"
done
