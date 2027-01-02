from datetime import date

from flask import Blueprint, abort, g, send_file

from .. import dates
from ..config import GROUP_NAME
from ..db import get_db
from ..export import build_workbook
from .auth import login_required

bp = Blueprint("export", __name__)


@bp.get("/export/<day>")
@login_required
def download(day):
    try:
        parsed = date.fromisoformat(day)
    except ValueError:
        abort(404)
    if parsed.isoformat() != day:  # only YYYY-MM-DD, not 20270104
        abort(404)

    if g.user["role"] != "admin" and parsed != dates.today():
        abort(403)

    # Every row saved that day, including kids who have been hidden since.
    rows = get_db().execute(
        """SELECT kids.name, kids.utr, attendance.present
           FROM attendance
           JOIN kids ON kids.id = attendance.kid_id
           WHERE attendance.day = ?
           ORDER BY kids.name COLLATE NOCASE, kids.id""",
        (day,),
    ).fetchall()
    if not rows:
        abort(404, "No attendance was saved for this day.")

    return send_file(
        build_workbook(day, GROUP_NAME, rows),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=f"checkin-{GROUP_NAME}-{day}.xlsx",
    )
