from pathlib import Path
from datetime import datetime
import sqlite3

DB_PATH = Path(__file__).resolve().parent / "data" / "hunterjob.db"


def get_conn():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True); conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY,
            source TEXT,
            title TEXT,
            desc TEXT DEFAULT '',
            price TEXT,
            link TEXT,
            paste TEXT,
            created_at TEXT,
            is_read INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    return conn


def add_job(
    job_id: str,
    source: str,
    title: str,
    desc: str,
    price: str,
    link: str,
    paste: str,
) -> bool:
    conn = get_conn()
    cur = conn.execute("SELECT 1 FROM jobs WHERE id = ?", (job_id,))
    if cur.fetchone():
        conn.close()
        return False
    now = datetime.now().strftime("%H:%M (%d.%m)")
    conn.execute(
        "INSERT INTO jobs (id, source, title, desc, price, link, paste,"
        " created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (job_id, source, title, desc, price, link, paste, now),
    )
    conn.commit()
    conn.close()
    return True


def get_all_jobs():
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM jobs ORDER BY is_read ASC, rowid DESC LIMIT 120"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_done(job_id: str):
    conn = get_conn()
    conn.execute("UPDATE jobs SET is_read = 1 WHERE id = ?", (job_id,))
    conn.commit()
    conn.close()
