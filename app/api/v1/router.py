from fastapi import APIRouter

from app.api.v1.routes import text

api_router = APIRouter()
api_router.include_router(text.router, prefix="/text", tags=["text"])
