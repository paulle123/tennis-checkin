import re

from flask import Blueprint, g, jsonify, request

from .. import dates
from ..db import get_db
from ..validation import validate_kid_name
from .auth import login_required

bp = Blueprint("kids", __name__)

MIN_UTR, MAX_UTR = 1.0, 16.5


def parse_utr(raw):
    """Return (utr, None) or (None, error). An empty UTR is None."""
    text = "" if raw is None else str(raw).strip()
    if not text:
        return None, None
    if re.fullmatch(r"[0-9]{1,2}([.,][0-9]+)?", text):
        utr = round(float(text.replace(",", ".")), 2)
        if MIN_UTR <= utr <= MAX_UTR:
            return utr, None
    return None, f"UTR must be a number from {MIN_UTR:g} to {MAX_UTR:g}."


def find_kid(db, name):
    """Find a kid by name, ignoring case; an active one wins over a hidden one."""
    # Compared in Python: SQLite's NOCASE only understands English letters.
    kids = db.execute("SELECT id, name, utr, active FROM kids ORDER BY active DESC, id")
    return next((kid for kid in kids if kid["name"].casefold() == name.casefold()), None)


@bp.post("/kids")
@login_required
def add():
    today = dates.today()
    if not dates.is_practice_day(today):
        return jsonify(error="No practice today."), 403

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="The form could not be read."), 400
    day = today.isoformat()
    if data.get("day") != day:
        return jsonify(error="The date has changed. Reload the page."), 409

    try:
        name = validate_kid_name(data.get("name"))
    except ValueError as error:
        return jsonify(error=str(error)), 400
    utr, error = parse_utr(data.get("utr"))
    if error:
        return jsonify(error=error), 400

    db = get_db()
    with db:  # the kid and the attendance mark are saved together or not at all
        # Take the write lock first, so two coaches can't add the same name at once.
        db.execute("BEGIN IMMEDIATE")
        kid = find_kid(db, name)
        if kid and kid["active"]:
            return jsonify(
                error=f"{kid['name']} is already on the list. "
                      "If you don't see the name, press Finish, then reload the page."
            ), 409
        if kid:  # hidden: bring back with its history; keep the old UTR if none was given
            kid_id, name = kid["id"], kid["name"]
            utr = kid["utr"] if utr is None else utr
            db.execute("UPDATE kids SET active = 1, utr = ? WHERE id = ?", (utr, kid_id))
        else:
            kid_id = db.execute(
                "INSERT INTO kids (name, utr, added_by) VALUES (?, ?, ?)",
                (name, utr, g.user["id"]),
            ).lastrowid
        db.execute(
            """INSERT INTO attendance (kid_id, day, present, checked_by)
               VALUES (?, ?, 1, ?)
               ON CONFLICT (kid_id, day) DO UPDATE SET
                 present = 1, checked_by = excluded.checked_by""",
            (kid_id, day, g.user["id"]),
        )
    return jsonify(id=kid_id, name=name, utr=utr), 201
