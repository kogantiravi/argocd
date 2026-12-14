docker build -t us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo/refund-mcp:latest .
gcloud auth configure-docker us-central1-docker.pkg.dev --quiet
docker push us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo/refund-mcp:latest
