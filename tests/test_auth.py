from __future__ import annotations

import pytest
from sqlalchemy import select

from hfms import create_app, db
from hfms.models import Role, User


@pytest.fixture()
def app():
    application = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key-that-is-long-enough",
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "WTF_CSRF_ENABLED": False,
        }
    )
    with application.app_context():
        db.create_all()
        role = Role(name="Super Administrator")
        user = User(full_name="Test Administrator", email="admin@example.test", status="active")
        user.set_password("correct-horse-battery-staple")
        user.roles.append(role)
        db.session.add(user)
        db.session.commit()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def test_dashboard_requires_authentication(client):
    response = client.get("/")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_active_user_can_sign_in_and_sign_out(client):
    response = client.post(
        "/login",
        data={"email": "ADMIN@example.test", "password": "correct-horse-battery-staple"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Hospital Admin" not in response.data

    response = client.post("/logout", follow_redirects=True)
    assert response.status_code == 200
    assert b"Sign in securely" in response.data


def test_invalid_password_is_rejected(client):
    response = client.post(
        "/login",
        data={"email": "admin@example.test", "password": "incorrect-password"},
    )
    assert response.status_code == 200
    assert b"Invalid email or password" in response.data


def test_inactive_user_cannot_sign_in(app, client):
    with app.app_context():
        user = db.session.scalar(select(User).where(User.email == "admin@example.test"))
        user.status = "suspended"
        db.session.commit()

    response = client.post(
        "/login",
        data={"email": "admin@example.test", "password": "correct-horse-battery-staple"},
    )
    assert response.status_code == 200
    assert b"Invalid email or password" in response.data


def test_external_next_url_is_not_followed(client):
    response = client.post(
        "/login?next=https://attacker.example/",
        data={"email": "admin@example.test", "password": "correct-horse-battery-staple"},
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")
