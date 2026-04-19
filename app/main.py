from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def read_root():
    return {"status": "success", "message": "DevSecOps Pipeline Active"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}

