from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from pathlib import Path
import os
import secrets
from datetime import date, datetime, timedelta

app = Flask(__name__)
app.secret_key = os.environ.get("STUDYSENSE_SECRET_KEY") or secrets.token_hex(32)
DB_PATH = Path(__file__).with_name("studysense.db")


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL,
                title TEXT NOT NULL,
                deadline TEXT NOT NULL,
                hours REAL NOT NULL,
                importance INTEGER NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)


def priority_for(task):
    """Transparent heuristic score; this is not a trained ML model."""
    if task["completed"]:
        return 0, "Completed"

    today = date.today()
    due = date.fromisoformat(task["deadline"])
    days_left = (due - today).days

    if days_left < 0:
        urgency = 100
    elif days_left == 0:
        urgency = 100
    elif days_left == 1:
        urgency = 90
    elif days_left <= 3:
        urgency = 75
    elif days_left <= 7:
        urgency = 55
    elif days_left <= 14:
        urgency = 35
    else:
        urgency = 15

    importance = (int(task["importance"]) / 5) * 100
    workload = min(float(task["hours"]) / 10 * 100, 100)

    score = round(0.40 * urgency + 0.35 * importance + 0.25 * workload)
    label = "High" if score >= 70 else "Medium" if score >= 40 else "Low"
    return score, label


def get_tasks():
    with db() as conn:
        rows = conn.execute("SELECT * FROM tasks ORDER BY deadline ASC").fetchall()

    tasks = []
    for row in rows:
        item = dict(row)
        item["score"], item["priority"] = priority_for(item)
        due = date.fromisoformat(item["deadline"])
        item["days_left"] = (due - date.today()).days
        tasks.append(item)
    return tasks


@app.route("/")
def index():
    tasks = get_tasks()
    total = len(tasks)
    completed = sum(t["completed"] for t in tasks)
    pending = total - completed
    overdue = sum(not t["completed"] and t["days_left"] < 0 for t in tasks)
    hours_left = round(sum(t["hours"] for t in tasks if not t["completed"]), 1)
    completion = round(completed / total * 100) if total else 0

    active = sorted(
        [t for t in tasks if not t["completed"]],
        key=lambda t: (-t["score"], t["deadline"])
    )
    next_task = active[0] if active else None

    # A simple seven-day agenda: tasks are shown on their deadline day.
    today = date.today()
    agenda = []
    for offset in range(7):
        day = today + timedelta(days=offset)
        day_tasks = [t for t in active if t["deadline"] == day.isoformat()]
        agenda.append({"date": day, "tasks": day_tasks})

    return render_template(
        "index.html", today_iso=date.today().isoformat(), today_label=date.today().strftime("%A, %d %B"),
        tasks=tasks, total=total, completed=completed,
        pending=pending, overdue=overdue, hours_left=hours_left,
        completion=completion, next_task=next_task, agenda=agenda
    )


@app.route("/tasks/add", methods=["POST"])
def add_task():
    subject = request.form.get("subject", "").strip()
    title = request.form.get("title", "").strip()
    deadline = request.form.get("deadline", "").strip()
    hours_raw = request.form.get("hours", "").strip()
    importance_raw = request.form.get("importance", "").strip()

    try:
        hours = float(hours_raw)
        importance = int(importance_raw)
        date.fromisoformat(deadline)
        if not subject or not title or hours <= 0 or hours > 24 or importance not in range(1, 6):
            raise ValueError
    except (ValueError, TypeError):
        flash("Please enter valid task details. Study hours must be between 0 and 24.", "error")
        return redirect(url_for("index"))

    with db() as conn:
        conn.execute(
            """INSERT INTO tasks(subject, title, deadline, hours, importance, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (subject, title, deadline, hours, importance, datetime.now().isoformat(timespec="seconds"))
        )
    flash("Study task added successfully.", "success")
    return redirect(url_for("index"))


@app.post("/tasks/<int:task_id>/toggle")
def toggle_task(task_id):
    with db() as conn:
        conn.execute("UPDATE tasks SET completed = CASE completed WHEN 0 THEN 1 ELSE 0 END WHERE id = ?", (task_id,))
    flash("Task progress updated.", "success")
    return redirect(url_for("index"))


@app.post("/tasks/<int:task_id>/delete")
def delete_task(task_id):
    with db() as conn:
        conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    flash("Task deleted.", "success")
    return redirect(url_for("index"))


@app.route("/about")
def about():
    return render_template("about.html")


if __name__ == "__main__":
    init_db()
    app.run(debug=False)
