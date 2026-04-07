from fastapi import APIRouter
from app.api.routers import dav, auth, users, calendar, system, contacts, tasks, journal, tokens, search, shares, backup, export_import, notifications

api_router = APIRouter()
api_router.include_router(system.router, tags=["system"])
api_router.include_router(dav.router, tags=["dav"])
api_router.include_router(auth.router, tags=["auth"])
api_router.include_router(users.router, tags=["users"])
api_router.include_router(calendar.router, tags=["calendar"])
api_router.include_router(contacts.router, tags=["contacts"])
api_router.include_router(tasks.router, tags=["tasks"])
api_router.include_router(journal.router, tags=["journal"])
api_router.include_router(tokens.router, tags=["tokens"])
api_router.include_router(search.router, tags=["search"])
api_router.include_router(shares.router, tags=["shares"])
api_router.include_router(backup.router, tags=["backup"])
api_router.include_router(export_import.router, tags=["export_import"])
api_router.include_router(notifications.router, tags=["notifications"])


