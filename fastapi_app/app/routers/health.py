from fastapi import APIRouter
import os

from ..core.constants import utc_now_iso

router = APIRouter()


@router.get("/health")
@router.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "port": os.getenv("PORT"),
        "timestamp": utc_now_iso(),
    }
