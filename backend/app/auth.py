import base64
import hashlib
import hmac
import json
import os
import time
from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.schemas import LoginRequest

bearer = HTTPBearer(auto_error=False)
TOKEN_TTL_SECONDS = 8 * 60 * 60


@dataclass(frozen=True)
class Principal:
    actor_id: str
    role: str


def _secret() -> bytes:
    return os.getenv("OPSBRIDGE_AUTH_SECRET", "opsbridge-local-demo-signing-key").encode("utf-8")


def _encode(payload: dict) -> str:
    raw = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).rstrip(b"=")
    signature = hmac.new(_secret(), raw, hashlib.sha256).digest()
    return raw.decode() + "." + base64.urlsafe_b64encode(signature).rstrip(b"=").decode()


def _decode(token: str) -> dict:
    try:
        body, signature = token.split(".", 1)
        expected = hmac.new(_secret(), body.encode(), hashlib.sha256).digest()
        supplied = base64.urlsafe_b64decode(signature + "=" * (-len(signature) % 4))
        if not hmac.compare_digest(expected, supplied):
            raise ValueError("Invalid token signature.")
        payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        if payload["exp"] < int(time.time()) or payload["role"] not in {"viewer", "operator"}:
            raise ValueError("Expired or invalid token.")
        return payload
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired bearer token.") from exc


def login(request: LoginRequest) -> dict:
    accounts = {
        "operator": ("operator", os.getenv("OPSBRIDGE_OPERATOR_PASSWORD", "operator")),
        "viewer": ("viewer", os.getenv("OPSBRIDGE_VIEWER_PASSWORD", "viewer")),
    }
    account = accounts.get(request.username)
    if account is None or not hmac.compare_digest(account[1], request.password):
        raise HTTPException(status_code=401, detail="Invalid username or password.")
    expires_at = int(time.time()) + TOKEN_TTL_SECONDS
    token = _encode({"sub": account[0], "role": account[0], "exp": expires_at})
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": TOKEN_TTL_SECONDS,
        "user": {"actor_id": account[0], "role": account[0]},
    }


def current_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> Principal:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Bearer authentication is required.")
    payload = _decode(credentials.credentials)
    return Principal(actor_id=payload["sub"], role=payload["role"])


def require_operator(principal: Principal = Depends(current_principal)) -> Principal:
    if principal.role != "operator":
        raise HTTPException(status_code=403, detail="Operator role is required.")
    return principal
