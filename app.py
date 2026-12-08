from pathlib import Path
import os
import sys
import sqlite3
import uuid
from datetime import datetime
from flask import (Flask, render_template, request, redirect, url_for,
                   flash, abort, send_from_directory)
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent

# Where your data lives. Normal run: next to app.py (so your existing
# memories.db keeps working). Packaged desktop app: ~/MindVault, because the
# app's own folder is temporary/read-only. Override with MINDVAULT_DATA.
if os.environ.get("MINDVAULT_DATA"):
    DATA_DIR = Path(os.environ["MINDVAULT_DATA"])
elif getattr(sys, "frozen", False):
    DATA_DIR = Path.home() / "MindVault"
else:
    DATA_DIR = BASE_DIR
DATA_DIR.mkdir(parents=True, exist_ok=True)
DATABASE = DATA_DIR / "memories.db"
UPLOAD_DIR = DATA_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# Allowed file types, grouped by the kind of attachment they become
ALLOWED = {
    "image": {"png", "jpg", "jpeg", "gif", "webp", "heic"},
    "pdf": {"pdf"},
    "audio": {"webm", "ogg", "oga", "mp3", "wav", "m4a", "aac", "opus"},
}
EXT_TO_KIND = {ext: kind for kind, exts in ALLOWED.items() for ext in exts}

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-secret-key-before-deploying"
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # 100 MB per request


def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'Personal',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS attachments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                memory_id INTEGER NOT NULL,
                stored_name TEXT NOT NULL,
                original_name TEXT NOT NULL,
                kind TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        db.commit()


def get_memory(memory_id):
    with get_db() as db:
        memory = db.execute(
            "SELECT * FROM memories WHERE id = ?", (memory_id,)
        ).fetchone()
    if memory is None:
        abort(404)
    return memory


def get_attachments(memory_id):
    with get_db() as db:
        return db.execute(
            "SELECT * FROM attachments WHERE memory_id = ? ORDER BY id",
            (memory_id,),
        ).fetchall()


def save_attachments(memory_id):
    """Save every file sent in the 'files' field. Returns (saved, skipped)."""
    saved, skipped = 0, 0
    now = datetime.now().isoformat(timespec="seconds")
    for f in request.files.getlist("files"):
        if not f or not f.filename:
            continue
        original = secure_filename(f.filename) or "file"
        ext = original.rsplit(".", 1)[-1].lower() if "." in original else ""
        kind = EXT_TO_KIND.get(ext)
        if kind is None:
            skipped += 1
            continue
        stored = f"{uuid.uuid4().hex}.{ext}"
        f.save(UPLOAD_DIR / stored)
        with get_db() as db:
            db.execute(
                """INSERT INTO attachments
                   (memory_id, stored_name, original_name, kind, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (memory_id, stored, original, kind, now),
            )
            db.commit()
        saved += 1
    return saved, skipped


def report_uploads(saved, skipped):
    if skipped:
        flash(f"{skipped} file(s) skipped: only images, PDFs and audio are allowed.", "error")


def delete_files(rows):
    for row in rows:
        try:
            (UPLOAD_DIR / row["stored_name"]).unlink()
        except FileNotFoundError:
            pass


@app.route("/")
def index():
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()

    sql = """SELECT m.*,
                    (SELECT COUNT(*) FROM attachments a WHERE a.memory_id = m.id) AS attach_count
             FROM memories m WHERE 1=1"""
    params = []
    if search:
        sql += " AND (m.title LIKE ? OR m.content LIKE ? OR m.category LIKE ?)"
        term = f"%{search}%"
        params.extend([term, term, term])
    if category:
        sql += " AND m.category = ?"
        params.append(category)
    sql += " ORDER BY m.updated_at DESC, m.id DESC"

    with get_db() as db:
        memories = db.execute(sql, params).fetchall()
        categories = db.execute(
            "SELECT DISTINCT category FROM memories ORDER BY category"
        ).fetchall()
        total = db.execute("SELECT COUNT(*) FROM memories").fetchone()[0]

    return render_template(
        "index.html",
        memories=memories,
        categories=[row["category"] for row in categories],
        total=total,
        search=search,
        selected_category=category,
    )


@app.route("/memory/new", methods=["GET", "POST"])
def add_memory():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        category = request.form.get("category", "Personal").strip() or "Personal"

        if not title or not content:
            flash("Please enter both a title and memory details.", "error")
            return render_template("memory_form.html", memory=None, attachments=[])

        now = datetime.now().isoformat(timespec="seconds")
        with get_db() as db:
            cur = db.execute(
                """INSERT INTO memories (title, content, category, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (title, content, category, now, now),
            )
            new_id = cur.lastrowid
            db.commit()
        saved, skipped = save_attachments(new_id)
        report_uploads(saved, skipped)
        flash("Memory saved successfully.", "success")
        return redirect(url_for("view_memory", memory_id=new_id))

    return render_template("memory_form.html", memory=None, attachments=[])


@app.route("/memory/<int:memory_id>")
def view_memory(memory_id):
    memory = get_memory(memory_id)
    return render_template("view_memory.html", memory=memory,
                           attachments=get_attachments(memory_id))


@app.route("/memory/<int:memory_id>/edit", methods=["GET", "POST"])
def edit_memory(memory_id):
    memory = get_memory(memory_id)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        category = request.form.get("category", "Personal").strip() or "Personal"

        if not title or not content:
            flash("Please enter both a title and memory details.", "error")
            return render_template("memory_form.html", memory=memory,
                                   attachments=get_attachments(memory_id))

        now = datetime.now().isoformat(timespec="seconds")
        with get_db() as db:
            db.execute(
                """UPDATE memories
                   SET title = ?, content = ?, category = ?, updated_at = ?
                   WHERE id = ?""",
                (title, content, category, now, memory_id),
            )
            db.commit()
        saved, skipped = save_attachments(memory_id)
        report_uploads(saved, skipped)
        flash("Memory updated successfully.", "success")
        return redirect(url_for("view_memory", memory_id=memory_id))

    return render_template("memory_form.html", memory=memory,
                           attachments=get_attachments(memory_id))


@app.route("/memory/<int:memory_id>/attach", methods=["POST"])
def attach_to_memory(memory_id):
    get_memory(memory_id)
    saved, skipped = save_attachments(memory_id)
    report_uploads(saved, skipped)
    if saved:
        with get_db() as db:
            db.execute("UPDATE memories SET updated_at = ? WHERE id = ?",
                       (datetime.now().isoformat(timespec="seconds"), memory_id))
            db.commit()
        flash(f"{saved} file(s) added.", "success")
    elif not skipped:
        flash("No file selected.", "error")
    return redirect(url_for("view_memory", memory_id=memory_id))


@app.route("/attachment/<int:attachment_id>/delete", methods=["POST"])
def delete_attachment(attachment_id):
    with get_db() as db:
        row = db.execute("SELECT * FROM attachments WHERE id = ?",
                         (attachment_id,)).fetchone()
        if row is None:
            abort(404)
        db.execute("DELETE FROM attachments WHERE id = ?", (attachment_id,))
        db.commit()
    delete_files([row])
    flash("Attachment removed.", "success")
    return redirect(url_for("view_memory", memory_id=row["memory_id"]))


@app.route("/service-worker.js")
def service_worker():
    # Served from the site root so it can control every page of the app.
    resp = send_from_directory(app.static_folder, "sw.js", mimetype="application/javascript")
    resp.headers["Service-Worker-Allowed"] = "/"
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.route("/offline")
def offline():
    return render_template("offline.html")


@app.route("/uploads/<path:stored_name>")
def uploaded_file(stored_name):
    return send_from_directory(UPLOAD_DIR, stored_name)


@app.route("/memory/<int:memory_id>/delete", methods=["POST"])
def delete_memory(memory_id):
    get_memory(memory_id)
    rows = get_attachments(memory_id)
    with get_db() as db:
        db.execute("DELETE FROM attachments WHERE memory_id = ?", (memory_id,))
        db.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        db.commit()
    delete_files(rows)
    flash("Memory deleted.", "success")
    return redirect(url_for("index"))


@app.errorhandler(413)
def too_large(_):
    flash("Upload too large (limit is 100 MB per save).", "error")
    return redirect(request.referrer or url_for("index"))


@app.context_processor
def inject_year():
    return {"current_year": datetime.now().year}


init_db()

if __name__ == "__main__":
    app.run(debug=True)
