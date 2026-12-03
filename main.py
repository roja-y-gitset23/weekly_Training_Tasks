from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def home():
    return {"message": "Hello! FastAPI is running inside Docker"}


@app.get("/students")
def students():
    return [
        { "id": 1, "name": "Rahul"},
        { "id": 2, "name": "Priya"}
    ]