import sqlite3

from flask import Blueprint, g, jsonify, render_template, request

from .. import dates
from ..config import GROUP_NAME
from ..db import get_db
from ..validation import KID_NAME_ERROR, MAX_KID_NAME_LENGTH
from .auth import login_required

bp = Blueprint("checkin", __name__)


@bp.get("/")
@login_required
def index():
    today = dates.today()
    # LEFT JOIN keeps kids with nothing saved today; they start as absent.
    kids = get_db().execute(
        """SELECT kids.id, kids.name, kids.utr,
                  COALESCE(attendance.present, 0) AS present
           FROM kids
           LEFT JOIN attendance
             ON attendance.kid_id = kids.id AND attendance.day = ?
           WHERE kids.active = 1
           ORDER BY kids.name COLLATE NOCASE, kids.id""",
        (today.isoformat(),),
    ).fetchall()
    return render_template(
        "checkin.html", kids=kids, today=today.isoformat(),
        practice_day=dates.is_practice_day(today), group_name=GROUP_NAME,
        name_error=KID_NAME_ERROR, max_name_length=MAX_KID_NAME_LENGTH,
    )


def parse_kids(data):
    """Return [(kid_id, present), ...], or None if the list is malformed."""
    kids = data.get("kids")
    if not isinstance(kids, list) or not kids:
        return None
    marks = []
    for kid in kids:
        if not isinstance(kid, dict):
            return None
        kid_id, present = kid.get("id"), kid.get("present")
        if type(kid_id) is not int or type(present) is not bool:
            return None
        marks.append((kid_id, present))
    return marks


@bp.post("/checkin")
@login_required
def save():
    today = dates.today()
    if not dates.is_practice_day(today):
        return jsonify(error="No practice today."), 403

    data = request.get_json(silent=True)
    marks = parse_kids(data) if isinstance(data, dict) else None
    if marks is None:
        return jsonify(error="The list could not be read."), 400

    # A page left open overnight must not save yesterday's marks as today's.
    day = today.isoformat()
    if data.get("day") != day:
        return jsonify(error="The date has changed. Reload the page."), 409

    db = get_db()
    try:
        with db:  # one transaction: commits all rows, or rolls all of them back
            db.executemany(
                """INSERT INTO attendance (kid_id, day, present, checked_by)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT (kid_id, day) DO UPDATE SET
                     present = excluded.present,
                     checked_by = excluded.checked_by""",
                [(kid_id, day, present, g.user["id"]) for kid_id, present in marks],
            )
    except sqlite3.IntegrityError:  # unknown kid or user
        return jsonify(error="The list is out of date. Reload the page."), 400
    return jsonify(saved=len(marks))
