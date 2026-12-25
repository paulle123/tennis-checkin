from flask import Flask, render_template
from db import close_db, get_db

app = Flask(__name__)
app.config["DATABASE_PATH"] = "checkin.db"
app.teardown_appcontext(close_db)

@app.route("/")
def index():
    kids = get_db().execute("SELECT * FROM kids WHERE active = 1 ORDER BY name").fetchall()
    return render_template("index.html", kids=kids)