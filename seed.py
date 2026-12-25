import sqlite3
import sys
from pathlib import Path

BASE = Path(__file__).parent

# Same fictional players, in the same order, as in index.html.
KIDS = [
    ("Mia Carter", 3.42),
    ("Leo Navarro", 4.15),
    ("Ava Lindholm", 2.87),
    ("Noah Okafor", 5.31),
    ("Zoe Petrov", 3.96),
    ("Ethan Brooks", 2.24),
    ("Lily Tanaka", 4.78),
    ("Owen Fischer", 1.95),
    ("Sofia Reyes", 5.6),
    ("Caleb Nguyen", 3.1),
    ("Ruby Hassan", 2.53),
    ("Max Delgado", 4.4),
]

schema = (BASE / "schema.sql").read_text(encoding="utf-8")
db = sqlite3.connect(BASE / "checkin.db")
db.executescript(schema)

if db.execute("SELECT COUNT(*) FROM kids").fetchone()[0] > 0:
    print("Already seeded")
    db.close()
    sys.exit()

db.executemany("INSERT INTO kids (name, utr) VALUES (?, ?)", KIDS)
db.commit()
db.close()
print(f"Seeded {len(KIDS)} kids")
