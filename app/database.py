import sqlite3
from pathlib import Path
from app.config import settings

def connect():
    Path(settings.database_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(settings.database_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS drafts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                source_text TEXT NOT NULL,
                draft_text TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

def add_draft(user_id: int, source_text: str, draft_text: str) -> int:
    with connect() as db:
        cur = db.execute(
            "INSERT INTO drafts(user_id, source_text, draft_text) VALUES (?, ?, ?)",
            (user_id, source_text, draft_text)
        )
        return int(cur.lastrowid)

def get_draft(draft_id: int):
    with connect() as db:
        return db.execute("SELECT * FROM drafts WHERE id = ?", (draft_id,)).fetchone()

def update_draft(draft_id: int, draft_text: str):
    with connect() as db:
        db.execute("UPDATE drafts SET draft_text = ? WHERE id = ?", (draft_text, draft_id))

def set_status(draft_id: int, status: str):
    with connect() as db:
        db.execute("UPDATE drafts SET status = ? WHERE id = ?", (status, draft_id))
