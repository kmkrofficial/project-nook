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
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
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
    # Basic CSP - Adjust as needed for specific scripts (e.g. if we add analytics)
    # Allowing 'self' and inline styles/scripts for now as Svelte often needs them or we need hashes.
    # For 'Strict' CSP we would need nonces.
    response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:;"
    return response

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
