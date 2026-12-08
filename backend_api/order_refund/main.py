from fastapi import FastAPI

from database import Base, engine
from orders_router import router as orders_router
from refunds_router import router as refunds_router

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Orders & Refunds API (MySQL - app)",
    version="1.0.0",
)

app.include_router(orders_router)
app.include_router(refunds_router)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}
