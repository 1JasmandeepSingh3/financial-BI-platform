"""Endpoints for signing up, logging in and logging out."""

from fastapi import APIRouter, HTTPException, Response
from sqlalchemy.exc import IntegrityError

from app.config import COOKIE_SECURE
from app.deps import SESSION_COOKIE, CurrentUser, DbSession, SessionToken
from app.models import User
from app.schemas import LoginRequest, RegisterRequest, UserResponse
from app.services import auth

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=201)
def register(data: RegisterRequest, db: DbSession):
    user = User(
        full_name=data.full_name,
        email=data.email.lower(),
        password_hash=auth.hash_password(data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # The email column is UNIQUE, so MySQL refuses a second account.
        raise HTTPException(status_code=409, detail="This email is already registered")
    return user


@router.post("/login", response_model=UserResponse)
def login(data: LoginRequest, response: Response, db: DbSession):
    user = auth.authenticate(db, data.email, data.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Wrong email or password")
    response.set_cookie(
        SESSION_COOKIE,
        auth.create_session(db, user),
        max_age=int(auth.SESSION_LIFETIME.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
    )
    return user


@router.post("/logout", status_code=204)
def logout(response: Response, db: DbSession, token: SessionToken = None):
    if token:
        auth.delete_session(db, token)
    response.delete_cookie(
        SESSION_COOKIE, httponly=True, samesite="lax", secure=COOKIE_SECURE
    )


@router.get("/me", response_model=UserResponse)
def me(user: CurrentUser):
    return user
