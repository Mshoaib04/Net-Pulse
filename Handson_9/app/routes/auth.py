from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db.database import get_session
from app.db.models import UserRow
from app.schemas import LoginRequest, TokenResponse, UserResponse
from app.security import create_access_token, dummy_hash, verify_password

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, response: Response, session: Annotated[Session, Depends(get_session, scope="function")]):
    user = session.scalar(select(UserRow).where(UserRow.username == data.username))
    valid = verify_password(data.password, user.hashed_password if user else dummy_hash)
    if user is None or not user.is_active or not valid:
        raise HTTPException(status_code=401, detail="Invalid credentials", headers={"WWW-Authenticate": "Bearer"})
    response.headers["Cache-Control"] = "no-store"
    return TokenResponse(access_token=create_access_token(user.username))


@router.get("/me", response_model=UserResponse)
def me(response: Response, user: Annotated[UserRow, Depends(get_current_user)]):
    response.headers["Cache-Control"] = "no-store"
    return user
