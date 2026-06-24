from fastapi import FastAPI

from app.database import Base, engine
from app.routers import admin, v1


Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="IIOEN Phase 1 API Core",
    description="Paid zero-trust data encryption API core. Protect the data itself, not just the channel.",
    version="0.1.0",
)

app.include_router(admin.router)
app.include_router(v1.router)


@app.get("/")
def home():
    return {
        "product": "IIOEN API",
        "phase": "Phase 1 - API Core",
        "status": "running",
        "version": "0.1.0",
    }
