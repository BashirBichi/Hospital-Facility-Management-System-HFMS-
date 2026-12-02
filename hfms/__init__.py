from __future__ import annotations

import os

import click
from flask import Flask, redirect, url_for
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import select

db = SQLAlchemy()
migrate = Migrate()
csrf = CSRFProtect()
login_manager = LoginManager()
login_manager.login_view = "main.login"
login_manager.login_message_category = "info"


def _database_uri() -> str:
    raw_url = os.getenv("DATABASE_URL", "sqlite:///hfms-dev.db")
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+psycopg://", 1)
    if raw_url.startswith("postgresql://"):
        return raw_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return raw_url


@login_manager.user_loader
def load_user(user_id: str):
    from hfms.models import User

    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    production = os.getenv("RENDER") == "true" or os.getenv("ENVIRONMENT", "").lower() == "production"
    secret_key = os.getenv("SECRET_KEY")
    if production and not secret_key and not (test_config and test_config.get("SECRET_KEY")):
        raise RuntimeError("SECRET_KEY must be configured in production.")

    app.config.from_mapping(
        SECRET_KEY=secret_key or "local-development-only-change-me",
        SQLALCHEMY_DATABASE_URI=_database_uri(),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True, "pool_recycle": 300},
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=production or os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true",
        PERMANENT_SESSION_LIFETIME=60 * 60 * 8,
        WTF_CSRF_TIME_LIMIT=3600,
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app)
    from hfms import models  # noqa: F401
    migrate.init_app(app, db)
    csrf.init_app(app)
    login_manager.init_app(app)

    from hfms.routes import main
    app.register_blueprint(main)

    @app.cli.command("init-db")
    def init_db() -> None:
        """Create missing database tables for the initial test deployment."""
        db.create_all()
        click.echo("Database schema initialized.")

    @app.cli.command("create-admin")
    @click.option("--email", envvar="HFMS_ADMIN_EMAIL", prompt=True)
    @click.option("--name", envvar="HFMS_ADMIN_NAME", prompt=True)
    @click.option("--password", envvar="HFMS_ADMIN_PASSWORD", prompt=True, hide_input=True, confirmation_prompt=True)
    def create_admin(email: str, name: str, password: str) -> None:
        """Create the first active super administrator without default credentials."""
        from hfms.models import Role, User

        normalized_email = email.strip().lower()
        if len(password) < 12:
            raise click.ClickException("Password must contain at least 12 characters.")
        existing = db.session.scalar(select(User).where(User.email == normalized_email))
        if existing:
            raise click.ClickException("A user with that email already exists.")
        role = db.session.scalar(select(Role).where(Role.name == "Super Administrator"))
        if role is None:
            role = Role(name="Super Administrator", description="Full system administration")
            db.session.add(role)
        user = User(full_name=name.strip(), email=normalized_email, status="active")
        user.set_password(password)
        user.roles.append(role)
        db.session.add(user)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        click.echo(f"Administrator created: {normalized_email}")

    return app
