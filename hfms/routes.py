from __future__ import annotations

from datetime import date, datetime, timezone
from urllib.parse import urljoin, urlparse

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import select

from hfms import db
from hfms.models import User, UserStatus

main = Blueprint("main", __name__)


def _safe_redirect_target(target: str | None) -> bool:
    if not target:
        return False
    host_url = urlparse(request.host_url)
    redirect_url = urlparse(urljoin(request.host_url, target))
    return redirect_url.scheme in {"http", "https"} and host_url.netloc == redirect_url.netloc


@main.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = db.session.scalar(select(User).where(User.email == email))
        if user is not None and user.is_active and user.verify_password(password):
            login_user(user, remember=False, fresh=True)
            user.last_login_at = datetime.now(timezone.utc)
            db.session.commit()
            target = request.args.get("next")
            return redirect(target if _safe_redirect_target(target) else url_for("main.dashboard"))
        flash("Invalid email or password, or the account is inactive.", "danger")
    return render_template("login.html")


@main.post("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "success")
    return redirect(url_for("main.login"))


@main.get("/")
@login_required
def dashboard():
    return render_template("dashboard.html", today=date.today())



@main.get("/healthz")
def healthcheck():
    return jsonify(status="ok"), 200
