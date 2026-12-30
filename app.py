
from flask import Flask, render_template, request, redirect, session, url_for
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

app = Flask(__name__)
app.secret_key = "change-this-secret-key-before-production"

DATABASE = "approval.db"


# Database connection
def get_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db


# Create database table
def init_db():
    db = get_db()

    db.execute("""
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_name TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            manager_comment TEXT DEFAULT ''
        )
    """)

    # Check whether manager_comment column exists
    columns = db.execute(
        "PRAGMA table_info(requests)"
    ).fetchall()

    column_names = [column["name"] for column in columns]

    if "manager_comment" not in column_names:
        db.execute(
            "ALTER TABLE requests ADD COLUMN manager_comment TEXT DEFAULT ''"
        )

    db.commit()
    db.close()


# Demo users
users = {
    "employee": {
        "password": generate_password_hash("emp123"),
        "role": "employee"
    },

    "manager": {
        "password": generate_password_hash("admin123"),
        "role": "manager"
    }
}


# Login
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")

        user = users.get(username)

        if user and check_password_hash(user["password"], password):

            session.clear()
            session["username"] = username
            session["role"] = user["role"]

            if user["role"] == "employee":
                return redirect(url_for("employee"))

            return redirect(url_for("manager"))

        return render_template(
            "login.html",
            error="Invalid username or password"
        )

    return render_template("login.html")


# Employee dashboard
@app.route("/employee")
def employee():

    if session.get("role") != "employee":
        return redirect(url_for("login"))

    db = get_db()

    requests_list = db.execute(
        """
        SELECT * FROM requests
        WHERE employee_name = ?
        ORDER BY id DESC
        """,
        (session["username"],)
    ).fetchall()

    db.close()

    return render_template(
        "employee.html",
        username=session["username"],
        requests=requests_list
    )


# Submit request
@app.route("/submit", methods=["POST"])
def submit():

    if session.get("role") != "employee":
        return redirect(url_for("login"))

    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()

    if not title or not description:
        return redirect(url_for("employee"))

    db = get_db()

    db.execute(
        """
        INSERT INTO requests
        (employee_name, title, description)
        VALUES (?, ?, ?)
        """,
        (session["username"], title, description)
    )

    db.commit()
    db.close()

    return redirect(url_for("employee"))


# Manager dashboard
@app.route("/manager")
def manager():

    if session.get("role") != "manager":
        return redirect(url_for("login"))

    db = get_db()

    requests_list = db.execute(
        """
        SELECT * FROM requests
        ORDER BY id DESC
        """
    ).fetchall()

    db.close()

    return render_template(
        "manager.html",
        username=session["username"],
        requests=requests_list
    )


# Manager approves or rejects request
@app.route("/decision/<int:request_id>", methods=["POST"])
def decision(request_id):

    if session.get("role") != "manager":
        return redirect(url_for("login"))

    status = request.form.get("status")
    comment = request.form.get("comment", "").strip()

    if status not in ["Approved", "Rejected"]:
        return redirect(url_for("manager"))

    db = get_db()

    db.execute(
        """
        UPDATE requests
        SET status = ?, manager_comment = ?
        WHERE id = ? AND status = 'Pending'
        """,
        (status, comment, request_id)
    )

    db.commit()
    db.close()

    return redirect(url_for("manager"))


# Logout
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# Run application
if __name__ == "__main__":

    init_db()

    app.run(debug=True)


