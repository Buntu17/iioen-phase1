from fastapi import FastAPI

from app.database import Base, engine
from app.routers import admin, v1


Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="IIOEN API",
    description="Paid zero-trust data encryption API. Protect the data itself, not just the channel.",
    version="0.2.0",
)


app.include_router(admin.router)
app.include_router(v1.router)


@app.get("/")
def home():
    return {
        "product": "IIOEN API",
        "status": "running",
        "version": "0.2.0",
        "phase": "Phase 2 - Zero-Trust Security Layer",
    }
