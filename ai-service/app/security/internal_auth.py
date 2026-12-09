"""HMAC-signed internal service authentication between Spring Boot and FastAPI."""

import base64
import hashlib
import hmac
import json
import time
from typing import Optional

from fastapi import Header, HTTPException, status

from app.config import get_settings
from app.models import VerifiedUserContext


MAX_TOKEN_AGE_SECONDS = 300


def sign_internal_context(context: VerifiedUserContext, secret: Optional[str] = None) -> str:
    """Create a compact HMAC-SHA256 signed token carrying verified user/tenant/role claims."""
    key = (secret or get_settings().internal_service_secret).encode("utf-8")
    payload = {
        "user_id": context.user_id,
        "username": context.username,
        "tenant_id": context.tenant_id,
        "role": context.role,
        "request_id": context.request_id,
        "iat": int(time.time()),
    }
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    encoded = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    sig = hmac.new(key, encoded.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{encoded}.{sig}"


def verify_internal_context(
    x_service_auth: Optional[str] = Header(default=None, alias="X-Service-Auth"),
) -> VerifiedUserContext:
    """FastAPI dependency that strictly verifies Spring Boot's signed identity context."""
    if not x_service_auth or "." not in x_service_auth:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or malformed X-Service-Auth internal identity token.",
        )

    encoded, provided_sig = x_service_auth.split(".", 1)
    key = get_settings().internal_service_secret.encode("utf-8")
    expected_sig = hmac.new(key, encoded.encode("ascii"), hashlib.sha256).hexdigest()

    if not hmac.compare_digest(provided_sig.lower(), expected_sig.lower()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid X-Service-Auth signature. Direct or tampered access rejected.",
        )

    padding = "=" * (-len(encoded) % 4)
    try:
        raw = base64.urlsafe_b64decode(encoded + padding)
        data = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Corrupted X-Service-Auth payload.",
        ) from exc

    issued_at = int(data.get("iat", 0))
    if abs(int(time.time()) - issued_at) > MAX_TOKEN_AGE_SECONDS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Expired X-Service-Auth internal token.",
        )

    return VerifiedUserContext(
        user_id=int(data["user_id"]),
        username=str(data["username"]),
        tenant_id=str(data["tenant_id"]),
        role=str(data["role"]).upper(),
        request_id=str(data["request_id"]),
    )
