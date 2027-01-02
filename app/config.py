"""All configuration comes from environment variables or a local .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Loaded here so `python run.py` and `flask` commands see the same values.
load_dotenv(BASE_DIR / ".env")


class Config:
    # Signs the session cookie. If this leaks, attackers can forge logins.
    SECRET_KEY = os.environ.get("SECRET_KEY")

    # Relative paths start at the project root, not the current folder.
    DATABASE_PATH = str(BASE_DIR / os.environ.get("DATABASE_PATH", "instance/checkin.db"))

    DEBUG = os.environ.get("FLASK_DEBUG") == "1"

    SESSION_COOKIE_HTTPONLY = True   # JS can't read the cookie
    SESSION_COOKIE_SAMESITE = "Lax"  # not sent on cross-site POSTs
    SESSION_COOKIE_SECURE = not DEBUG  # HTTPS only, except in local development

    # Tokens last as long as the session. The default is 1 hour, which would
    # break "Log out" on a page left open during a long practice.
    WTF_CSRF_TIME_LIMIT = None
