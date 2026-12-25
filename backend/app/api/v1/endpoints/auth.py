"""
TruthLens 2.0 Authentication Endpoints (PBKDF2-HMAC-SHA256 + HS256 Bearer Tokens)
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field

from ....core.security import create_access_token, decode_access_token, hash_password, verify_password
from ....db.database import db

router = APIRouter()


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


def get_optional_current_user(authorization: Optional[str] = Header(default=None)) -> Optional[Dict[str, Any]]:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    payload = decode_access_token(token)
    if not payload or not payload.get("sub"):
        return None
    with db.connection() as conn:
        row = conn.execute(
            "SELECT id, email, full_name, role, is_active, created_at FROM users WHERE id = ?",
            (payload["sub"],),
        ).fetchone()
    if not row or not row["is_active"]:
        return None
    return dict(row)


def require_current_user(user: Optional[Dict[str, Any]] = Depends(get_optional_current_user)) -> Dict[str, Any]:
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Valid Bearer authentication token is required.",
        )
    return user


@router.post("/register", status_code=201, summary="Create a TruthLens user account")
def register_user(req: RegisterRequest) -> Dict[str, Any]:
    email_clean = req.email.strip().lower()
    if "@" not in email_clean or "." not in email_clean.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    user_id = f"USR-{uuid.uuid4().hex[:10].upper()}"
    now_iso = datetime.now(timezone.utc).isoformat()
    pw_hash = hash_password(req.password)

    with db.connection() as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email_clean,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="An account with this email already exists.")
        conn.execute(
            """
            INSERT INTO users (id, email, full_name, password_hash, role, is_active, created_at)
            VALUES (?, ?, ?, ?, 'user', 1, ?)
            """,
            (user_id, email_clean, req.full_name.strip(), pw_hash, now_iso),
        )

    db.log_audit("user_registered", "user", user_id, actor_id=user_id, details={"email": email_clean})
    token = create_access_token(subject=user_id, role="user")
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user_id, "email": email_clean, "full_name": req.full_name.strip(), "role": "user"},
    }


@router.post("/login", summary="Sign in with email and password")
def login_user(req: LoginRequest) -> Dict[str, Any]:
    email_clean = req.email.strip().lower()
    with db.connection() as conn:
        row = conn.execute(
            "SELECT id, email, full_name, password_hash, role, is_active FROM users WHERE email = ?",
            (email_clean,),
        ).fetchone()
    if not row or not row["is_active"] or not verify_password(req.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    token = create_access_token(subject=row["id"], role=row["role"])
    db.log_audit("user_login", "user", row["id"], actor_id=row["id"])
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": row["id"], "email": row["email"], "full_name": row["full_name"], "role": row["role"]},
    }


@router.get("/me", summary="Return authenticated user profile")
def get_me(user: Dict[str, Any] = Depends(require_current_user)) -> Dict[str, Any]:
    return user
