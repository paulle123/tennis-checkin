"""Data access: raw sqlite3, parameterized queries only."""
import sqlite3

import click
from flask import current_app, g
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

MIN_PASSWORD_LENGTH = 8


def get_db():
    """One connection per request, cached on Flask's `g` object."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    # WAL: readers don't block writers. Stored in the file, so set once.
    db.execute("PRAGMA journal_mode = WAL")
    with current_app.open_resource("schema.sql") as f:
        db.executescript(f.read().decode("utf8"))
    db.commit()


@click.command("init-db")
@with_appcontext
def init_db_command():
    """Create the tables. Safe to run again."""
    init_db()
    click.echo("Database initialized.")


@click.command("create-user")
@click.argument("name")
@click.option("--role", type=click.Choice(["admin", "coach"]), required=True)
@with_appcontext
def create_user_command(name, role):
    """Create a user who can log in."""
    name = name.strip()
    if not name:
        raise click.ClickException("Name cannot be empty.")

    password = click.prompt("Password", hide_input=True, confirmation_prompt=True)
    if len(password) < MIN_PASSWORD_LENGTH:
        raise click.ClickException(
            f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
        )

    db = get_db()
    try:
        db.execute(
            "INSERT INTO users (name, password_hash, role) VALUES (?, ?, ?)",
            (name, generate_password_hash(password), role),
        )
    except sqlite3.IntegrityError:
        raise click.ClickException(f"User '{name}' already exists.")
    except sqlite3.OperationalError as e:
        raise click.ClickException(f"{e}. Did you run init-db?")
    db.commit()
    click.echo(f"Created {role} '{name}'.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(create_user_command)
