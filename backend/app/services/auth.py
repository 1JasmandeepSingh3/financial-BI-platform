"""Password hashing and login sessions."""

import hashlib
import secrets
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import User, UserSession, utc_now

SESSION_LIFETIME = timedelta(days=7)

password_hasher = PasswordHasher()

# Checked when the email is unknown, so that case takes as long as a wrong password.
# Otherwise the response time would reveal which emails have an account.
UNKNOWN_USER_HASH = password_hasher.hash(secrets.token_urlsafe())


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def authenticate(db: Session, email: str, password: str) -> User | None:
    """Return the user if the email and password match, otherwise None."""
    user = db.scalar(select(User).where(User.email == email.lower()))
    try:
        password_hasher.verify(
            user.password_hash if user else UNKNOWN_USER_HASH, password
        )
    except VerifyMismatchError:
        return None
    return user


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(db: Session, user: User) -> str:
    """Save a new login session and return the token for the browser's cookie."""
    now = utc_now()
    db.execute(
        delete(UserSession).where(
            UserSession.user_id == user.id, UserSession.expires_at <= now
        )
    )
    token = secrets.token_urlsafe(32)
    db.add(
        UserSession(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=now + SESSION_LIFETIME,
        )
    )
    db.commit()
    return token


def get_user_by_token(db: Session, token: str) -> User | None:
    """Return the user this token belongs to, unless it is unknown or expired."""
    return db.scalar(
        select(User)
        .join(UserSession, UserSession.user_id == User.id)
        .where(
            UserSession.token_hash == hash_token(token),
            UserSession.expires_at > utc_now(),
        )
    )


def delete_session(db: Session, token: str) -> None:
    db.execute(delete(UserSession).where(UserSession.token_hash == hash_token(token)))
    db.commit()
