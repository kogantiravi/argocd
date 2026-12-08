
deploy db:- from yaml file

build docker image and push to repo 
docker build -t student-api:1.0.0 .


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
