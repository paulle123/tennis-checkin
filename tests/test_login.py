import pytest
from werkzeug.security import generate_password_hash

from app import login_limit

PASSWORD = "right-password"
START = 1_800_000_000


@pytest.fixture
def clock(monkeypatch):
    """A clock the test can move."""
    time = {"now": START}
    monkeypatch.setattr(login_limit, "now", lambda: time["now"])
    return time


@pytest.fixture
def login(app, execute, clock):
    """Try to log in from a given address and return the response."""
    execute(
        "UPDATE users SET password_hash = ?",
        generate_password_hash(PASSWORD, method="pbkdf2:sha256:1"),  # fast, tests only
    )

    def run(name="Coach", password="wrong", address="203.0.113.1", headers=None):
        return app.test_client().post(
            "/login", data={"name": name, "password": password},
            environ_base={"REMOTE_ADDR": address}, headers=headers,
        )

    return run


def succeeded(response):
    return response.status_code == 302 and response.location == "/"


def test_five_mistakes_then_wait(login, clock):
    for _ in range(5):
        assert login().location == "/login"

    blocked = login(password=PASSWORD)  # even the right password
    assert blocked.status_code == 429
    assert "Too many attempts. Try again in 15 min." in blocked.text
    assert blocked.headers["Retry-After"] == "900"

    clock["now"] += 899
    assert login(password=PASSWORD).status_code == 429
    clock["now"] += 1  # waiting attempts did not extend the block
    assert succeeded(login(password=PASSWORD))


def test_four_mistakes_are_fine_and_success_resets(login):
    for _ in range(3):
        for _ in range(4):
            login()
        assert succeeded(login(password=PASSWORD))


def test_name_case_does_not_bypass_the_limit(login):
    for name in ("Coach", "coach", "COACH", " Coach ", "cOACH"):
        login(name)
    assert login("coacH").status_code == 429


def test_unknown_name_is_limited_the_same_way(login):
    statuses = [login("Nobody").status_code for _ in range(6)]
    assert statuses == [302] * 5 + [429]


def test_block_does_not_affect_others(login):
    for _ in range(6):
        login("Coach")
    assert succeeded(login("Admin", PASSWORD))
    assert succeeded(login("Coach", PASSWORD, address="203.0.113.2"))


def test_one_address_trying_many_names(login):
    for i in range(20):
        assert login(f"name{i}").status_code == 302
    assert login("Coach", PASSWORD).status_code == 429


def test_ipv6_neighbours_count_as_one(login):
    for i in range(5):
        login(address=f"2001:db8:1:1::{i}")
    assert login(address="2001:db8:1:1::ffff").status_code == 429
    assert login(address="2001:db8:1:2::1").status_code == 302


def test_proxy_header_is_used_only_when_configured(app, login):
    for i in range(5):
        login(headers={"Fly-Client-IP": f"198.51.100.{i}"})
    assert login(headers={"Fly-Client-IP": "198.51.100.99"}).status_code == 429

    app.config["CLIENT_IP_HEADER"] = "Fly-Client-IP"
    assert login(headers={"Fly-Client-IP": "198.51.100.99"}).status_code == 302


def test_old_attempts_are_deleted_and_names_are_not_stored(login, clock, query):
    login("typed-password-here")
    assert "typed-password-here" not in str(query("SELECT * FROM login_attempts"))
    clock["now"] += login_limit.WINDOW
    login("Coach")
    assert query("SELECT COUNT(*) FROM login_attempts") == [(1,)]
