import re
from datetime import date, datetime, timezone

import pytest

from app import dates

KID_COUNT = 12


def payload(present, day="2027-01-04"):
    """The whole list, as the page sends it."""
    kids = [{"id": i, "present": i in present} for i in range(1, KID_COUNT + 1)]
    return {"day": day, "kids": kids}


def present_ids(client):
    """Ids of the kids shown as present on the check-in page."""
    return re.findall(r'data-id="(\d+)"[^>]*aria-pressed="true"', client.get("/").text)


def test_finish_saves_the_whole_list(coach, query):
    response = coach.post("/checkin", json=payload({1, 3}))

    assert response.status_code == 200
    rows = query("SELECT kid_id, day, present, checked_by FROM attendance ORDER BY kid_id")
    assert rows == [(i, "2027-01-04", int(i in {1, 3}), 1) for i in range(1, KID_COUNT + 1)]


def test_page_shows_saved_attendance(coach):
    assert present_ids(coach) == []
    coach.post("/checkin", json=payload({1, 3}))
    assert sorted(present_ids(coach)) == ["1", "3"]


def test_second_finish_updates_rows(coach, query):
    coach.post("/checkin", json=payload({1, 3}))
    response = coach.post("/checkin", json=payload({2}))

    assert response.status_code == 200
    assert query("SELECT COUNT(*) FROM attendance") == [(KID_COUNT,)]
    assert query("SELECT kid_id FROM attendance WHERE present = 1") == [(2,)]


def test_next_day_starts_absent_and_keeps_history(coach, query, monkeypatch):
    coach.post("/checkin", json=payload({1}))
    monkeypatch.setattr(dates, "today", lambda: date(2027, 1, 5))

    assert present_ids(coach) == []
    coach.post("/checkin", json=payload({2}, day="2027-01-05"))
    assert query("SELECT day, kid_id FROM attendance WHERE present = 1 ORDER BY day") == [
        ("2027-01-04", 1), ("2027-01-05", 2)
    ]


def test_one_bad_row_saves_nothing(coach, query):
    data = payload({1})
    data["kids"].append({"id": 999, "present": True})

    assert coach.post("/checkin", json=data).status_code == 400
    assert query("SELECT COUNT(*) FROM attendance") == [(0,)]


@pytest.mark.parametrize("data", [
    None, [], {"day": "2027-01-04"}, {"day": "2027-01-04", "kids": []},
    {"day": "2027-01-04", "kids": [{"id": 1, "present": "no"}]},
    {"day": "2027-01-04", "kids": [{"id": "1", "present": True}]},
])
def test_malformed_list_is_rejected(coach, query, data):
    assert coach.post("/checkin", json=data).status_code == 400
    assert query("SELECT COUNT(*) FROM attendance") == [(0,)]


def test_page_from_another_day_is_rejected(coach, query):
    assert coach.post("/checkin", json=payload({1}, day="2027-01-03")).status_code == 409
    assert query("SELECT COUNT(*) FROM attendance") == [(0,)]


def test_login_is_required(guest, query):
    for response in (guest.get("/"), guest.post("/checkin", json=payload({1}))):
        assert response.status_code == 302
        assert response.location == "/login"
    assert query("SELECT COUNT(*) FROM attendance") == [(0,)]


def test_csrf_is_required(app, coach, query):
    app.config["WTF_CSRF_ENABLED"] = True
    assert coach.post("/checkin", json=payload({1})).status_code == 400
    assert query("SELECT COUNT(*) FROM attendance") == [(0,)]


@pytest.mark.parametrize("day", [date(2027, 1, 8), date(2027, 1, 9), date(2027, 1, 10)])
def test_friday_to_sunday_is_blocked(coach, query, monkeypatch, day):
    monkeypatch.setattr(dates, "today", lambda: day)

    page = coach.get("/").text
    assert "No practice today" in page
    assert "Finish check-in" not in page
    assert coach.post("/checkin", json=payload({1}, day.isoformat())).status_code == 403
    assert query("SELECT COUNT(*) FROM attendance") == [(0,)]


def test_allow_any_day_opens_friday(app, coach, monkeypatch):
    app.config["ALLOW_ANY_DAY"] = True
    monkeypatch.setattr(dates, "today", lambda: date(2027, 1, 8))

    assert "No practice today" not in coach.get("/").text
    assert coach.post("/checkin", json=payload({1}, "2027-01-08")).status_code == 200


def test_thursday_is_open(coach, monkeypatch):
    monkeypatch.setattr(dates, "today", lambda: date(2027, 1, 7))
    assert coach.post("/checkin", json=payload({1}, "2027-01-07")).status_code == 200


@pytest.mark.parametrize("utc, expected", [
    (datetime(2027, 1, 5, 5, 59, tzinfo=timezone.utc), date(2027, 1, 4)),  # winter, UTC-6
    (datetime(2027, 1, 5, 6, 0, tzinfo=timezone.utc), date(2027, 1, 5)),
    (datetime(2027, 7, 6, 4, 59, tzinfo=timezone.utc), date(2027, 7, 5)),  # summer, UTC-5
    (datetime(2027, 7, 6, 5, 0, tzinfo=timezone.utc), date(2027, 7, 6)),
])
def test_day_changes_at_midnight_in_chicago(utc, expected):
    assert dates.chicago_date(utc) == expected


def test_hidden_kid_is_not_listed(app, coach):
    from app.db import get_db
    with app.app_context():
        get_db().execute("UPDATE kids SET active = 0, utr = NULL WHERE id = 1")
        get_db().execute("UPDATE kids SET utr = NULL WHERE id = 2")
        get_db().commit()
    page = coach.get("/").text
    assert "Mia Carter" not in page
    assert '<span class="utr">-</span>' in page


def test_seed_kids_twice(app, query):
    result = app.test_cli_runner().invoke(args=["seed-kids"])
    assert result.output.strip() == "Already seeded"
    assert query("SELECT COUNT(*) FROM kids") == [(KID_COUNT,)]
