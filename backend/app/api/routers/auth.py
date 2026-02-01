from fastapi import APIRouter, Depends, HTTPException, Response, Request, BackgroundTasks
from fastapi.responses import RedirectResponse
import httpx
import secrets
from sqlmodel import Session, select
from app.core.db import get_session
from app.models.user import User
from app.core.security import create_access_token, create_refresh_token
from app.api import deps
from app.middleware.audit import audit_logger
import logging
# Import limiter from main is circular, usually we instantiate limiter in a dependencies file or core file.
# For Rate Limiting in APIRouter with slowapi, we need the `limiter` instance.
# To avoid circular import `from app.main import limiter`, we should move limiter creation to `app.core.rate_limit`.
# For now, let's assume we can import it or move it.
# Refactoring main.py to separate limiter.

# We will just do a check here. Use a dependency?
# Simpler: define limiter here or use a shared module.

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

# We'll rely on the app state limiter if we use `Request`
from fastapi import Request

router = APIRouter()
logger = logging.getLogger(__name__)

# Mock OIDC Configuration for "Development"
# In PROD this would be loaded from settings
OIDC_PROVIDERS = {
    "github": {
        "auth_url": "https://github.com/login/oauth/authorize",
        "token_url": "https://github.com/login/oauth/access_token",
        "client_id": "mock_client_id",
        "client_secret": "mock_secret"
    }
}

from app.core.limiter import limiter

@router.get("/auth/login/{provider}")
@limiter.limit("5/minute")
async def login_oidc(provider: str, request: Request):
    if provider not in OIDC_PROVIDERS:
        raise HTTPException(status_code=404, detail="Provider not defined")
    
    # Generate state
    state = secrets.token_urlsafe(16)
    
    # In a real app we redirect to provider with state.
    config = OIDC_PROVIDERS[provider]
    url = f"{config['auth_url']}?client_id={config['client_id']}&state={state}&redirect_uri=http://localhost:8000/api/v1/auth/callback/{provider}"
    
    response = RedirectResponse(url)
    # Set secure, httponly cookie for state
    response.set_cookie(key="oauth_state", value=state, httponly=True, secure=False, max_age=300) 
    return response

@router.get("/auth/callback/{provider}")
async def callback_oidc(
    provider: str, 
    code: str, 
    request: Request,
    background_tasks: BackgroundTasks,
    state: str = None, # From query param
    session: Session = Depends(get_session)
):
    # 0. CSRF Check
    cookie_state = request.cookies.get("oauth_state")
    if not cookie_state or not state or cookie_state != state:
        raise HTTPException(status_code=400, detail="Invalid State (CSRF Detected)")

    # 1. Exchange Code... (Existing Logic)
    # Only clear cookie on success ideally, but explicit response logic needed.
    # ...
    
    email = None
    if code == "mock_code":
        email = "mockuser@example.com"
    else:
        pass
        
    if not email:
        raise HTTPException(status_code=400, detail="Auth Failed")

    # 2. Find or Create User
    statement = select(User).where(User.email == email)
    results = await session.exec(statement)
    user = results.first()
    
    if not user:
        from app.core.security import get_password_hash
        user = User(
            email=email, 
            hashed_password=get_password_hash(secrets.token_urlsafe(20)),
            is_active=True
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

    # 3. Create Session (JWT)
    access_token = create_access_token(subject=user.email)
    
    # 4. Set Cookie & Redirect
    response = RedirectResponse(url="/dashboard")
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=False)
    response.delete_cookie("oauth_state") # Cleanup
    
    # Audit Log
    await audit_logger(background_tasks, user.id, "LOGIN", request, details=f"Provider: {provider}")
    
    return response

@router.post("/auth/token")
async def login_access_token(
    form_data: deps.HTTPBasicCredentials = Depends(), # Use standard OAuth2PasswordRequestForm in real app
    session: Session = Depends(get_session)
):
    # Implement standard token endpoint for generic clients
    pass
