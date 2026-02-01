from fastapi import APIRouter
from app.api.routers import dav, auth

api_router = APIRouter()
api_router.include_router(dav.router, tags=["dav"])
api_router.include_router(auth.router, tags=["auth"])

