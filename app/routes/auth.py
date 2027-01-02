from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from ..db import get_db

bp = Blueprint("auth", __name__)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        password = request.form.get("password", "")

        user = get_db().execute(
            "SELECT id, password_hash FROM users WHERE name = ?", (name,)
        ).fetchone()

        # Same message for both cases, so it doesn't reveal which names exist.
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid name or password.")
            return redirect(url_for("auth.login"))

        session.clear()  # drop anything left from before login
        session["user_id"] = user["id"]
        return redirect(url_for("checkin.index"))

    return render_template("login.html")


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
