from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.rapidapi_gateway import verify_rapidapi_proxy_request


router = APIRouter(prefix="/rapidapi", tags=["rapidapi-launch"])


@router.get("/health")
async def rapidapi_health(
    request: Request,
    db: Session = Depends(get_db),
):
    context = verify_rapidapi_proxy_request(
        db=db,
        request=request,
        body_bytes=b"",
    )

    return {
        "status": "rapidapi_gateway_ready",
        "service": "iioen-api",
        "launch_mode": "RapidAPI-first",
        "message": "RapidAPI proxy-secret validation passed.",
        "rapidapi_context": context,
    }
