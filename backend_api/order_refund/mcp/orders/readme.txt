  docker build -t us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo/orders-mcp:latest .
  gcloud auth configure-docker us-central1-docker.pkg.dev --quiet
  docker push us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo/orders-mcp:latest




docker build \
  -t us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo/orders-mcp:latest \
  -t us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo/orders-mcp:v1.1 \
  .


###push###

docker push us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo/orders-mcp:latest
docker push us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo/orders-mcp:v1.1
