"""The practice calendar. The server decides what "today" is, not the phone."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from flask import current_app

CHICAGO = ZoneInfo("America/Chicago")
THURSDAY = 3  # date.weekday(): Monday is 0


def chicago_date(moment):
    """The calendar date in Chicago at a given timezone-aware moment."""
    return moment.astimezone(CHICAGO).date()


def today():
    return chicago_date(datetime.now(timezone.utc))


def is_practice_day(day):
    """Monday to Thursday, or any day when ALLOW_ANY_DAY=1."""
    return current_app.config["ALLOW_ANY_DAY"] or day.weekday() <= THURSDAY
