from io import BytesIO

import pytest
from openpyxl import load_workbook

TODAY, EARLIER = "2027-01-04", "2026-12-28"


@pytest.fixture(autouse=True)
def saved_days(execute):
    """Two kids saved today, one on an earlier day."""
    for kid_id, day, present in [(1, TODAY, 1), (2, TODAY, 0), (3, EARLIER, 1)]:
        execute(
            "INSERT INTO attendance (kid_id, day, present, checked_by) VALUES (?, ?, ?, 1)",
            kid_id, day, present,
        )


def read_sheet(response):
    assert response.status_code == 200
    return load_workbook(BytesIO(response.data)).active


def values(response):
    return [list(row) for row in read_sheet(response).iter_rows(values_only=True)]


def test_file_contents(coach):
    response = coach.get(f"/export/{TODAY}")

    assert values(response) == [
        ["Date", "Group", "Name", "UTR", "Present"],
        [TODAY, "Academy", "Leo Navarro", 4.15, "No"],
        [TODAY, "Academy", "Mia Carter", 3.42, "Yes"],
    ]
    assert f"checkin-Academy-{TODAY}.xlsx" in response.headers["Content-Disposition"]


def test_empty_utr_is_an_empty_cell(coach, execute):
    execute("UPDATE kids SET utr = NULL WHERE id = 1")
    assert values(coach.get(f"/export/{TODAY}"))[2][3] is None


def test_hidden_kid_stays_in_history(admin, execute):
    execute("UPDATE kids SET active = 0 WHERE id = 3")
    assert values(admin.get(f"/export/{EARLIER}"))[1:] == [
        [EARLIER, "Academy", "Ava Lindholm", 2.87, "Yes"]
    ]


@pytest.mark.parametrize("name", ["=1+1", "+1", "-1+2", "@SUM(A1)", '=HYPERLINK("http://x.test")'])
def test_formula_like_names_are_text(coach, execute, name):
    # The form rejects most of these now; the export must be safe on its own.
    execute("UPDATE kids SET name = ? WHERE id = 1", name)

    sheet = read_sheet(coach.get(f"/export/{TODAY}"))
    cell = next(row[2] for row in sheet.iter_rows(min_row=2) if row[2].value == name)
    assert cell.data_type == "s"  # "f" would be a formula
    assert cell.quotePrefix


def test_admin_can_download_any_day(admin):
    assert admin.get(f"/export/{TODAY}").status_code == 200
    assert admin.get(f"/export/{EARLIER}").status_code == 200


def test_coach_can_download_only_today(coach):
    assert coach.get(f"/export/{TODAY}").status_code == 200
    assert coach.get(f"/export/{EARLIER}").status_code == 403
    assert coach.get("/export/2027-01-05").status_code == 403


def test_role_is_read_on_every_request(admin, execute):
    assert admin.get(f"/export/{EARLIER}").status_code == 200
    execute("UPDATE users SET role = 'coach' WHERE id = 2")
    assert admin.get(f"/export/{EARLIER}").status_code == 403


def test_deleted_user_is_logged_out(admin, execute):
    execute("DELETE FROM users WHERE id = 2")
    assert admin.get(f"/export/{EARLIER}").location == "/login"


def test_login_is_required(guest):
    response = guest.get(f"/export/{TODAY}")
    assert (response.status_code, response.location) == (302, "/login")


@pytest.mark.parametrize("day", ["2026-12-29", "nonsense", "20270104", "2027-02-30"])
def test_nothing_to_download(admin, day):
    assert admin.get(f"/export/{day}").status_code == 404
