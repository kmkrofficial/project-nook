from fastapi import FastAPI, Request, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from contextlib import asynccontextmanager
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from app.core.config import settings
from app.core.db import init_db
from app.core.limiter import limiter

# Rate Limiter already instanced
import logging
from logging.handlers import RotatingFileHandler
import os

# Setup Logging
log_dir = "../logs"
if not os.path.exists(log_dir):
    os.makedirs(log_dir, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(),
        RotatingFileHandler(os.path.join(log_dir, "backend.log"), maxBytes=10*1024*1024, backupCount=5, encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    yield
    # Shutdown

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="A self-hosted CalDAV/CardDAV server with a modern web dashboard. "
                "Supports calendar events, contacts, tasks, journal entries, "
                "file-based vault storage, sharing, and DAV protocol compatibility.",
    version="1.1.0",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
    lifespan=lifespan,
    openapi_tags=[
        {"name": "system", "description": "System status, setup, metrics, backup/restore"},
        {"name": "auth", "description": "Authentication, login, registration, sessions, CSRF"},
        {"name": "users", "description": "User management (admin)"},
        {"name": "calendar", "description": "Calendar event CRUD with recurring event support"},
        {"name": "contacts", "description": "Contact management with category/tag support"},
        {"name": "tasks", "description": "Task management with priority levels"},
        {"name": "journal", "description": "Date-based journal entries in Markdown"},
        {"name": "search", "description": "Full-text search across all content types"},
        {"name": "shares", "description": "Resource sharing between users"},
        {"name": "tokens", "description": "App token generation for DAV clients"},
        {"name": "notifications", "description": "Upcoming event reminders and today view"},
        {"name": "export_import", "description": "Bulk export/import for calendar and contacts"},
        {"name": "dav", "description": "CalDAV/CardDAV protocol endpoints (PROPFIND, REPORT, MKCALENDAR, etc.)"},
        {"name": "backup", "description": "System backup and restore (superuser only)"},
    ],
)

# 1. Rate Limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# 2. Security Headers Middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; manifest-src 'self';"
    return response

# 2b. CSRF Protection Middleware (double-submit cookie)
CSRF_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
CSRF_EXEMPT_PATHS = {"/api/v1/auth/token", "/api/v1/auth/register", "/api/v1/system/setup", "/api/v1/auth/refresh"}

@app.middleware("http")
async def csrf_protection(request: Request, call_next):
    if request.method not in CSRF_SAFE_METHODS:
        # Check if this is an API call with cookie auth (browser)
        has_cookie = "access_token" in request.cookies
        is_bearer = request.headers.get("authorization", "").startswith("Bearer ")
        is_basic = request.headers.get("authorization", "").startswith("Basic ")
        
        path = request.url.path
        if has_cookie and not is_bearer and not is_basic and path not in CSRF_EXEMPT_PATHS:
            csrf_cookie = request.cookies.get("csrf_token", "")
            csrf_header = request.headers.get("x-csrf-token", "")
            if not csrf_cookie or csrf_cookie != csrf_header:
                from fastapi.responses import JSONResponse
                return JSONResponse(status_code=403, content={"detail": "CSRF token missing or invalid"})
    
    return await call_next(request)

# 3. Trusted Host
app.add_middleware(
    TrustedHostMiddleware, 
    allowed_hosts=["localhost", "127.0.0.1", settings.DOMAIN, "*.nook.local"] # Add config domain
)

# 4. GZip
app.add_middleware(GZipMiddleware, minimum_size=1000)

from app.api.api import api_router
app.include_router(api_router, prefix=settings.API_V1_STR) # We should apply limits in routers or globally if desired

@app.get("/")
@limiter.limit("10/minute") # Example limit for root
async def root(request: Request):
    return {"message": "Welcome to Project Nook"}

# Discovery Redirects
@app.get("/.well-known/caldav")
@app.get("/.well-known/carddav")
async def discovery_redirect():
    # Redirect to the main DAV endpoint. 
    # The DAV router will request Basic Auth, then route to the user's specific home.
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/api/v1/dav", status_code=307) # Temporary Redirect
