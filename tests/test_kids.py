from datetime import date

import pytest

from app import dates
from app.validation import KID_NAME_ERROR, validate_kid_name

DAY = "2027-01-04"


def new_kid(name="Nina Park", utr="", day=DAY):
    return {"day": day, "name": name, "utr": utr}


@pytest.mark.parametrize("client_name, user_id", [("coach", 1), ("admin", 2)])
def test_add_child(request, query, client_name, user_id):
    client = request.getfixturevalue(client_name)
    response = client.post("/kids", json=new_kid("  Nina   Park ", "3,5"))

    assert response.status_code == 201
    assert response.json == {"id": 13, "name": "Nina Park", "utr": 3.5}
    assert query("SELECT name, utr, active, added_by FROM kids WHERE id = 13") == [
        ("Nina Park", 3.5, 1, user_id)
    ]
    # Only the new kid is saved; other marks wait for Finish.
    assert query("SELECT kid_id, day, present, checked_by FROM attendance") == [
        (13, DAY, 1, user_id)
    ]
    assert "Nina Park" in client.get("/").text


def test_utr_is_optional(coach, query):
    assert coach.post("/kids", json=new_kid()).json["utr"] is None
    assert query("SELECT utr FROM kids WHERE id = 13") == [(None,)]


def test_active_name_is_an_error(coach, query):
    response = coach.post("/kids", json=new_kid("mia CARTER"))

    assert response.status_code == 409
    assert "Mia Carter is already on the list" in response.json["error"]
    assert query("SELECT COUNT(*) FROM kids") == [(12,)]
    assert query("SELECT COUNT(*) FROM attendance") == [(0,)]


def test_duplicate_check_ignores_case_in_any_alphabet(coach):
    assert coach.post("/kids", json=new_kid("Оля")).status_code == 201
    assert coach.post("/kids", json=new_kid("оля")).status_code == 409


@pytest.mark.parametrize("utr, expected", [("", 3.42), ("4.1", 4.1)])
def test_hidden_kid_is_reactivated(coach, query, execute, utr, expected):
    execute("UPDATE kids SET active = 0 WHERE id = 1")
    execute("INSERT INTO attendance (kid_id, day, present, checked_by) VALUES (1, '2026-12-28', 1, 1)")

    response = coach.post("/kids", json=new_kid("mia carter", utr))

    assert response.json == {"id": 1, "name": "Mia Carter", "utr": expected}
    assert query("SELECT active, utr FROM kids WHERE id = 1") == [(1, expected)]
    assert query("SELECT COUNT(*) FROM kids") == [(12,)]
    assert query("SELECT day, present FROM attendance ORDER BY day") == [("2026-12-28", 1), (DAY, 1)]


@pytest.mark.parametrize("name, utr", [
    ("Bad\x00Name", ""), (None, ""),
    ("Nina", "abc"), ("Nina", "nan"), ("Nina", "0.5"), ("Nina", "17"), ("Nina", "-3"),
])
def test_invalid_input_is_rejected(coach, query, name, utr):
    assert coach.post("/kids", json=new_kid(name, utr)).status_code == 400
    assert query("SELECT COUNT(*) FROM kids") == [(12,)]


def test_login_is_required(guest, query):
    response = guest.post("/kids", json=new_kid())
    assert (response.status_code, response.location) == (302, "/login")
    assert query("SELECT COUNT(*) FROM kids") == [(12,)]


def test_csrf_is_required(app, coach, query):
    app.config["WTF_CSRF_ENABLED"] = True
    assert coach.post("/kids", json=new_kid()).status_code == 400
    assert query("SELECT COUNT(*) FROM kids") == [(12,)]


def test_blocked_day_and_stale_page(coach, query, monkeypatch):
    assert coach.post("/kids", json=new_kid(day="2027-01-03")).status_code == 409
    monkeypatch.setattr(dates, "today", lambda: date(2027, 1, 8))
    assert coach.post("/kids", json=new_kid(day="2027-01-08")).status_code == 403
    assert query("SELECT COUNT(*) FROM kids") == [(12,)]


@pytest.mark.parametrize("typed, stored", [
    ("Mary-Kate Smith", "Mary-Kate Smith"),
    ("O'Brien", "O'Brien"),
    ("O’Brien", "O'Brien"),
    ("José", "José"),
    ("Jose\u0301", "Jos\u00e9"),  # e + accent becomes one character
    ("Паша", "Паша"),
    ("  Ann \u00a0  Lee ", "Ann Lee"),
    ("x" * 60, "x" * 60),
])
def test_valid_name_is_saved(coach, query, typed, stored):
    response = coach.post("/kids", json=new_kid(typed))

    assert response.status_code == 201
    assert response.json["name"] == stored
    assert query("SELECT name FROM kids WHERE id = 13") == [(stored,)]


@pytest.mark.parametrize("name", [
    "4444", "Mia2", "Mia@", "---", "", "   ", "'", "=Mia", "Mia_K", "Mia\u200b", "x" * 61,
])
def test_invalid_name_saves_nothing(coach, query, name):
    response = coach.post("/kids", json=new_kid(name))

    assert response.status_code == 400
    assert response.json["error"] == KID_NAME_ERROR
    assert query("SELECT COUNT(*) FROM kids") == [(12,)]
    assert query("SELECT COUNT(*) FROM attendance") == [(0,)]


def test_both_apostrophes_are_the_same_kid(coach):
    assert coach.post("/kids", json=new_kid("O’Brien")).status_code == 201
    assert coach.post("/kids", json=new_kid("O'Brien")).status_code == 409


def test_seed_names_follow_the_rule(query):
    for (name,) in query("SELECT name FROM kids"):
        assert validate_kid_name(name) == name
