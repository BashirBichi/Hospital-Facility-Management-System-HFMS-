from __future__ import annotations

from datetime import date

from flask import Blueprint, render_template

main = Blueprint("main", __name__)


@main.get("/")
def dashboard():
    return render_template("dashboard.html", today=date.today())
