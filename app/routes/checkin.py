from flask import Blueprint, render_template

from .auth import login_required

bp = Blueprint("checkin", __name__)


@bp.get("/")
@login_required
def index():
    return render_template("checkin.html")
