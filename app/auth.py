import os, hashlib, hmac, secrets
from datetime import datetime, timedelta, timezone
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from .database import get_db
from .models import User


SECRET = os.getenv("SECRET_KEY", "dev-secret-key-change-me-0123456789abcdef")
oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/login")


def hash_password(p: str) -> str:
    salt = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", p.encode(), salt.encode(), 100_000).hex()
    return f"{salt}${h}"


def verify_password(p: str, stored: str) -> bool:
    salt, h = stored.split("$")
    return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256", p.encode(), salt.encode(), 100_000).hex(), h)


def create_token(username: str) -> str:
    return jwt.encode({"sub": username, "exp": datetime.now(timezone.utc) + timedelta(hours=8)}, SECRET, "HS256")


def current_user(token: str = Depends(oauth2), db: Session = Depends(get_db)) -> User:
    try:
        name = jwt.decode(token, SECRET, algorithms=["HS256"])["sub"]
    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid token")
    user = db.scalar(select(User).where(User.username == name))
    if not user:
        raise HTTPException(401, "User not found")
    return user