from fastapi import FastAPI
from api.routers.order_router import router as order_router

app = FastAPI(title="ORDER API", version="1.0.0")

app.include_router(order_router, prefix="/v1")

@app.get("/")
def read_root():
    return {"message": "Welcome to the ORDER API"}