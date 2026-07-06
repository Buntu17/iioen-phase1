from fastapi import FastAPI

from app.database import Base, engine
from app.db_migrations import run_phase3_migrations
from app.routers import admin, rapidapi, v1


Base.metadata.create_all(bind=engine)
run_phase3_migrations()


app = FastAPI(
    title="IIOEN API",
    description="Intelligently Integrated Online Encrypted Network — zero-trust encryption API.",
    version="3.0.0-rapidapi-first",
)


@app.get("/")
def root():
    return {
        "name": "IIOEN",
        "full_name": "Intelligently Integrated Online Encrypted Network",
        "version": "3.0.0-rapidapi-first",
        "status": "online",
        "launch_mode": "RapidAPI-first",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "iioen-api",
    }


app.include_router(admin.router)
app.include_router(v1.router)
app.include_router(rapidapi.router)
