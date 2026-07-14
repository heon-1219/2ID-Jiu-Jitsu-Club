from datetime import datetime, timedelta, timezone
import hmac
import os

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from api.models import LoginRequest


bearer = HTTPBearer(auto_error=False)


def admin_username() -> str:
    return os.getenv("ADMIN_USERNAME", "2idsbdeumt")


def admin_password() -> str:
    return os.getenv("ADMIN_PASSWORD", "1q2w3e4r!!")


def jwt_secret() -> str:
    return os.getenv("JWT_SECRET", "replace-this-mvp-secret-before-production")


def login(request: LoginRequest) -> str:
    valid_username = hmac.compare_digest(request.username, admin_username())
    valid_password = hmac.compare_digest(request.password, admin_password())
    if not (valid_username and valid_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid administrator credentials.")
    expires_at = datetime.now(timezone.utc) + timedelta(hours=12)
    return jwt.encode({"sub": admin_username(), "exp": expires_at}, jwt_secret(), algorithm="HS256")


def require_admin(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin login required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = jwt.decode(credentials.credentials, jwt_secret(), algorithms=["HS256"])
    except jwt.InvalidTokenError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin login required.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
    if not hmac.compare_digest(str(payload.get("sub", "")), admin_username()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin login required.")
    return admin_username()
