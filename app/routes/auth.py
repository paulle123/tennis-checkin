import math
from functools import wraps

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from ..db import get_db
from ..login_limit import clear_attempts, client_address, start_attempt

bp = Blueprint("auth", __name__)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        # Read from the database every time, so a changed role or a deleted
        # user takes effect at once instead of at the next login.
        g.user = get_db().execute(
            "SELECT id, name, role FROM users WHERE id = ?", (session.get("user_id"),)
        ).fetchone()
        if g.user is None:
            session.clear()
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        password = request.form.get("password", "")

        db = get_db()
        address = client_address()
        wait = start_attempt(db, name, address)
        if wait:  # refused even with the right password, or guessing would still work
            flash(f"Too many attempts. Try again in {math.ceil(wait / 60)} min.")
            return render_template("login.html"), 429, {"Retry-After": str(wait)}

        user = db.execute(
            "SELECT id, password_hash FROM users WHERE name = ?", (name,)
        ).fetchone()

        # Same message for both cases, so it doesn't reveal which names exist.
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid name or password.")
            return redirect(url_for("auth.login"))

        clear_attempts(db, name, address)
        session.clear()  # drop anything left from before login
        session["user_id"] = user["id"]
        return redirect(url_for("checkin.index"))

    return render_template("login.html")


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
