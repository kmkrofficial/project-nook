from slowapi import Limiter
from slowapi.util import get_remote_address
from fastapi import Request


def get_rate_limit_key(request: Request) -> str:
    """Rate limit by user ID if authenticated, otherwise by IP."""
    # Check for access_token cookie or Authorization header
    token = request.cookies.get("access_token")
    if token:
        from app.core.security import decode_token
        payload = decode_token(token)
        if payload and payload.get("sub"):
            return f"user:{payload['sub']}"
    
    auth_header = request.headers.get("authorization", "")
    if auth_header.startswith("Bearer "):
        from app.core.security import decode_token
        payload = decode_token(auth_header[7:])
        if payload and payload.get("sub"):
            return f"user:{payload['sub']}"
    
    return get_remote_address(request)


limiter = Limiter(key_func=get_rate_limit_key)
