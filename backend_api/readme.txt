
deploy db:- from yaml file

build docker image and push to repo 
docker build -t student-api:1.0.0 .

###push to repo
REPO_BASE="us-central1-docker.pkg.dev/pivotal-keep-513920-k5/ravi-repo"
IMAGE_URI_VERSIONED="${REPO_BASE}/student-api:1.0.0"
IMAGE_URI_LATEST="${REPO_BASE}/student-api:latest"

gcloud auth configure-docker us-central1-docker.pkg.dev --quiet
docker tag student-api:1.0.0 "${IMAGE_URI_VERSIONED}"
docker tag student-api:1.0.0 "${IMAGE_URI_LATEST}"
docker push "${IMAGE_URI_VERSIONED}"
docker push "${IMAGE_URI_LATEST}"


delpoy API 


##get from API
curl -X GET "http://127.0.0.1:8000/students/1"


##post to API
curl -X PATCH "http://127.0.0.1:8000/students/1" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Alex Rivera",
    "email": "alex.rivera@example.com",
    "age": 21,
    "major": "Data Science"
  }'
