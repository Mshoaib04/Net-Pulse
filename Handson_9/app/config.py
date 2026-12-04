import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") or secrets.token_urlsafe(48)
if len(JWT_SECRET_KEY.encode()) < 32:
    raise ValueError("JWT_SECRET_KEY must be at least 32 bytes")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = 30
CORS_ORIGINS = [origin.strip() for origin in os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174",
).split(",") if origin.strip()]
