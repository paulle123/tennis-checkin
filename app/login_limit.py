"""Slows down password guessing.

Attempts are kept in the database, not in memory, so both gunicorn workers
share them and a restart doesn't reset them.
"""
import hashlib
import ipaddress
import time

from flask import current_app, request

WINDOW = 15 * 60       # seconds
MAX_PER_NAME = 5       # failures for one name from one address
MAX_PER_ADDRESS = 20   # failures for any names; higher, the club shares one Wi-Fi


def now():
    return int(time.time())


def client_address():
    """The visitor's address. Behind Fly's proxy it comes from a header."""
    header = current_app.config["CLIENT_IP_HEADER"]
    raw = (request.headers.get(header) if header else None) or request.remote_addr or ""
    try:
        address = ipaddress.ip_address(raw)
    except ValueError:
        return "unknown"
    if address.version == 6:  # one home or phone gets a whole /64, so count it as one
        return str(ipaddress.ip_network((address, 64), strict=False))
    return str(address)


def hash_name(name):
    """People sometimes type a password into the name field; don't store it."""
    return hashlib.sha256(name.casefold().encode("utf-8", "replace")).hexdigest()


def start_attempt(db, name, address):
    """Return seconds to wait, or record the attempt and return 0.

    Recording before the password check means parallel requests can't slip past.
    """
    name_hash, moment = hash_name(name), now()
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("DELETE FROM login_attempts WHERE attempted_at <= ?", (moment - WINDOW,))
        by_name = db.execute(
            """SELECT attempted_at FROM login_attempts WHERE address = ? AND name_hash = ?
               ORDER BY attempted_at DESC LIMIT 1 OFFSET ?""",
            (address, name_hash, MAX_PER_NAME - 1),
        ).fetchone()
        by_address = db.execute(
            """SELECT attempted_at FROM login_attempts WHERE address = ?
               ORDER BY attempted_at DESC LIMIT 1 OFFSET ?""",
            (address, MAX_PER_ADDRESS - 1),
        ).fetchone()
        waits = [row["attempted_at"] + WINDOW - moment for row in (by_name, by_address) if row]
        if waits:
            return max(waits)
        db.execute(
            "INSERT INTO login_attempts (address, name_hash, attempted_at) VALUES (?, ?, ?)",
            (address, name_hash, moment),
        )
    return 0


def clear_attempts(db, name, address):
    """After a successful login, forget this person's earlier mistakes."""
    with db:
        db.execute(
            "DELETE FROM login_attempts WHERE address = ? AND name_hash = ?",
            (address, hash_name(name)),
        )
