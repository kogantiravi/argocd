docker build -t us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo/refund-mcp:latest .
gcloud auth configure-docker us-central1-docker.pkg.dev --quiet
docker push us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo/refund-mcp:latest


docker build \
  -t us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo/refund-mcp:latest \
  -t us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo/refund-mcp:v1.2 \
  .


###push###

docker push us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo/refund-mcp:latest
docker push us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo/refund-mcp:v1.2
