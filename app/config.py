"""All configuration comes from environment variables or a local .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Version 1 has one group.
GROUP_NAME = "Academy"

# Loaded here so `python run.py` and `flask` commands see the same values.
load_dotenv(BASE_DIR / ".env")


class Config:
    # Signs the session cookie. If this leaks, attackers can forge logins.
    SECRET_KEY = os.environ.get("SECRET_KEY")

    # Relative paths start at the project root, not the current folder.
    DATABASE_PATH = str(BASE_DIR / os.environ.get("DATABASE_PATH", "instance/checkin.db"))

    DEBUG = os.environ.get("FLASK_DEBUG") == "1"

    # Lets you test check-in from Friday to Sunday. Leave off in production.
    ALLOW_ANY_DAY = os.environ.get("ALLOW_ANY_DAY") == "1"

    # Fly's proxy puts the visitor's address here. Trusted only on Fly, which sets
    # FLY_APP_NAME; anywhere else a visitor could send the header themselves.
    CLIENT_IP_HEADER = "Fly-Client-IP" if os.environ.get("FLY_APP_NAME") else None

    SESSION_COOKIE_HTTPONLY = True   # JS can't read the cookie
    SESSION_COOKIE_SAMESITE = "Lax"  # not sent on cross-site POSTs
    SESSION_COOKIE_SECURE = not DEBUG  # HTTPS only, except in local development

    # Tokens last as long as the session. The default is 1 hour, which would
    # break "Log out" on a page left open during a long practice.
    WTF_CSRF_TIME_LIMIT = None
