from fastapi import FastAPI, Header
import os


app = FastAPI(
    root_path=os.getenv("ROOT_PATH"),
    title="Auth Service",
    description="Authentication service",
    version="1.0.0",
)

@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}

@app.get("/hello")
def hello(x_user_id: str = Header(...)):
    return {"message": "hello", "user": x_user_id}