from fastapi import APIRouter
from app.api.routers import dav

api_router = APIRouter()
api_router.include_router(dav.router, tags=["dav"])
