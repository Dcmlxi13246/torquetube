import sqlite3
from pathlib import Path

DB_FILE = Path.home() / ".local/share/torquetube/torquetube.db"

def connect():
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_FILE)
    db.execute("""CREATE TABLE IF NOT EXISTS history (
        id TEXT, title TEXT, channel TEXT,
        watched_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    db.execute("CREATE TABLE IF NOT EXISTS approved (id TEXT PRIMARY KEY, name TEXT)")
    db.execute("""CREATE TABLE IF NOT EXISTS rejected (
        id TEXT PRIMARY KEY, title TEXT, channel TEXT)""")
    db.execute("CREATE TABLE IF NOT EXISTS allowed (id TEXT PRIMARY KEY)")
    return db

def add_history(video):
    with connect() as db:
        db.execute("INSERT INTO history (id, title, channel) VALUES (?, ?, ?)",
                   (video["id"], video["title"], video.get("channel")))

def approve(video):
    with connect() as db:
        db.execute("INSERT OR REPLACE INTO approved VALUES (?, ?)",
                   (video["channel_id"], video["channel"]))

def unapprove(video):
    with connect() as db:
        db.execute("DELETE FROM approved WHERE id = ?", (video["channel_id"],))

def approved():
    with connect() as db:
        return dict(db.execute("SELECT id, name FROM approved"))

def reject(video):
    with connect() as db:
        db.execute("INSERT OR REPLACE INTO rejected VALUES (?, ?, ?)",
                   (video["id"], video["title"], video.get("channel")))
        db.execute("DELETE FROM allowed WHERE id = ?", (video["id"],))

def rejected():
    with connect() as db:
        return db.execute("SELECT id, title, channel FROM rejected").fetchall()

def allow(video):
    """Rescue one video from the rejected list and the word filter."""
    with connect() as db:
        db.execute("DELETE FROM rejected WHERE id = ?", (video["id"],))
        db.execute("INSERT OR REPLACE INTO allowed VALUES (?)", (video["id"],))

def forget_rejections(channel):
    with connect() as db:
        db.execute("DELETE FROM rejected WHERE channel = ?", (channel,))

def allowed():
    with connect() as db:
        return {row[0] for row in db.execute("SELECT id FROM allowed")}

def watched(limit=50):
    with connect() as db:
        return db.execute("""SELECT id, title, channel, date(max(watched_at), 'localtime')
            FROM history GROUP BY id ORDER BY max(watched_at) DESC LIMIT ?""",
            (limit,)).fetchall()
