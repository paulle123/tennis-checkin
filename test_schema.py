import sqlite3

db = sqlite3.connect(":memory:")
db.executescript(open("schema.sql", encoding="utf-8").read())
db.execute("INSERT INTO kids (id, name) VALUES (1, 'Mia')")

ADD = "INSERT INTO attendance (kid_id, day, present, checked_by) VALUES (?, ?, ?, 'Pasha')"

def check(title, sql, args, should_work):
    try:
        db.execute(sql, args)
        worked = True
    except sqlite3.IntegrityError:
        worked = False
    print("PASS" if worked == should_work else "FAIL", "-", title)

check("first check-in works", ADD, (1, "2026-12-24", 1), True)
check("same kid, next day works", ADD, (1, "2026-12-25", 1), True)
check("same kid, same day is blocked", ADD, (1, "2026-12-24", 1), False)
check("empty day is blocked", ADD, (1, None, 1), False)
check("present = 5 is blocked", ADD, (1, "2026-12-26", 5), False)
check("unknown kid is blocked", ADD, (99, "2026-12-24", 1), False)
check("deleting a kid with history is blocked", "DELETE FROM kids WHERE id = ?", (1,), False)