from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.models import User, UserSession, utc_now
from app.services.auth import hash_token

ASHA = {
    "full_name": "Asha Rao",
    "email": "asha@example.com",
    "password": "correct-horse-1",
}
LOGIN = {"email": ASHA["email"], "password": ASHA["password"]}


@pytest.fixture
def asha(client):
    """Asha has an account but is not logged in."""
    response = client.post("/api/auth/register", json=ASHA)
    assert response.status_code == 201
    return response.json()


def test_register_returns_the_user_without_any_password(asha):
    assert asha == {"id": asha["id"], "full_name": "Asha Rao", "email": "asha@example.com"}


def test_password_is_stored_as_argon2_hash(asha, db):
    stored = db.scalar(select(User.password_hash))
    assert stored.startswith("$argon2id$")
    assert ASHA["password"] not in stored


def test_same_email_cannot_register_twice_even_in_capitals(client, asha):
    response = client.post(
        "/api/auth/register", json={**ASHA, "email": "ASHA@Example.com"}
    )
    assert response.status_code == 409


@pytest.mark.parametrize(
    "change",
    [
        {"email": "asha@"},
        {"password": "short"},
        {"password": "x" * 129},
        {"full_name": "   "},
        {"full_name": "x" * 101},
    ],
)
def test_register_rejects_bad_input(client, db, change):
    response = client.post("/api/auth/register", json={**ASHA, **change})
    assert response.status_code == 422
    assert db.scalar(select(func.count(User.id))) == 0


def test_login_then_me(client, asha):
    assert client.post("/api/auth/login", json=LOGIN).json() == asha
    assert client.get("/api/auth/me").json() == asha


def test_login_ignores_capitals_in_email(client, asha):
    response = client.post(
        "/api/auth/login", json={**LOGIN, "email": "Asha@Example.COM"}
    )
    assert response.status_code == 200


def test_login_cookie_settings(client, asha):
    cookie = client.post("/api/auth/login", json=LOGIN).headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert "max-age=604800" in cookie


def test_only_the_token_hash_is_stored(client, asha, db):
    client.post("/api/auth/login", json=LOGIN)
    token = client.cookies["session"]
    stored = db.scalar(select(UserSession.token_hash))
    assert stored != token
    assert stored == hash_token(token)


def test_wrong_password_and_unknown_email_look_the_same(client, asha):
    wrong_password = client.post(
        "/api/auth/login", json={**LOGIN, "password": "wrong-password"}
    )
    unknown_email = client.post(
        "/api/auth/login", json={**LOGIN, "email": "nobody@example.com"}
    )
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()
    assert "session" not in client.cookies


def test_me_needs_a_login(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_rejects_a_made_up_token(client, asha):
    client.cookies.set("session", "made-up-token")
    assert client.get("/api/auth/me").status_code == 401


def test_expired_session_is_rejected_and_removed_at_next_login(client, asha, db):
    client.post("/api/auth/login", json=LOGIN)
    session = db.scalar(select(UserSession))
    session.expires_at = utc_now() - timedelta(seconds=5)
    db.commit()
    assert client.get("/api/auth/me").status_code == 401

    client.post("/api/auth/login", json=LOGIN)
    assert client.get("/api/auth/me").status_code == 200
    db.rollback()  # start a fresh read, so we see what the API just saved
    assert db.scalar(select(func.count(UserSession.id))) == 1


def test_logout_ends_the_session_on_the_server(client, asha):
    client.post("/api/auth/login", json=LOGIN)
    token = client.cookies["session"]
    assert client.post("/api/auth/logout").status_code == 204
    assert "session" not in client.cookies

    # Even someone who copied the old cookie can no longer use it.
    client.cookies.set("session", token)
    assert client.get("/api/auth/me").status_code == 401


def test_logout_without_login_is_fine(client):
    assert client.post("/api/auth/logout").status_code == 204


def test_each_user_sees_only_themselves(client, asha):
    ravi = {
        "full_name": "Ravi Shah",
        "email": "ravi@example.com",
        "password": "another-pass-2",
    }
    client.post("/api/auth/register", json=ravi)
    client.post("/api/auth/login", json=LOGIN)
    assert client.get("/api/auth/me").json()["email"] == "asha@example.com"
    client.post(
        "/api/auth/login", json={"email": ravi["email"], "password": ravi["password"]}
    )
    assert client.get("/api/auth/me").json()["email"] == "ravi@example.com"
