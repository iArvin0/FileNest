import json
import secrets
import sqlite3
import time
from contextlib import closing
from pathlib import Path


class Store:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
        PRAGMA journal_mode=WAL;
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,lang TEXT DEFAULT 'fa',banned INTEGER DEFAULT 0,created REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS bundles(code TEXT PRIMARY KEY,title TEXT NOT NULL,active INTEGER DEFAULT 1,created REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS files(id INTEGER PRIMARY KEY,bundle TEXT REFERENCES bundles(code),kind TEXT NOT NULL,file_id TEXT NOT NULL,caption TEXT);
        CREATE TABLE IF NOT EXISTS channels(id INTEGER PRIMARY KEY,url TEXT NOT NULL,title TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS deletions(chat INTEGER,message INTEGER,due REAL,attempts INTEGER DEFAULT 0,PRIMARY KEY(chat,message));
        CREATE TABLE IF NOT EXISTS deliveries(id INTEGER PRIMARY KEY,user INTEGER,code TEXT,status TEXT,created REAL);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,action TEXT,created REAL);
        CREATE TABLE IF NOT EXISTS broadcasts(id INTEGER PRIMARY KEY,chat INTEGER,message INTEGER,status TEXT DEFAULT 'draft',created REAL);
        CREATE TABLE IF NOT EXISTS broadcast_targets(job INTEGER,user INTEGER,status TEXT DEFAULT 'pending',PRIMARY KEY(job,user));
        CREATE INDEX IF NOT EXISTS deletions_due ON deletions(due);
        CREATE INDEX IF NOT EXISTS files_bundle ON files(bundle);
        CREATE INDEX IF NOT EXISTS deliveries_created ON deliveries(created);
        CREATE INDEX IF NOT EXISTS broadcast_pending ON broadcast_targets(job,status);
        """)
        columns = {r[1] for r in self.db.execute("PRAGMA table_info(broadcasts)")}
        if "next_due" not in columns:
            self.db.execute("ALTER TABLE broadcasts ADD COLUMN next_due REAL DEFAULT 0")
        if "delete_seconds" not in {
            r[1] for r in self.db.execute("PRAGMA table_info(bundles)")
        }:
            self.db.execute("ALTER TABLE bundles ADD COLUMN delete_seconds INTEGER")
        if "link_caption" not in {
            r[1] for r in self.db.execute("PRAGMA table_info(bundles)")
        }:
            self.db.execute("ALTER TABLE bundles ADD COLUMN link_caption TEXT")
        # Do not replay deliveries whose outcome is unknown after a crash.
        self.db.execute(
            "UPDATE broadcast_targets SET status='unknown' WHERE status='sending'"
        )
        self.db.execute("UPDATE deliveries SET status='partial' WHERE status='started'")
        self.db.commit()

    def queue_broadcast(self, job):
        with self.db:
            changed = self.db.execute(
                "UPDATE broadcasts SET status='queued' WHERE id=? AND status='draft'",
                (job,),
            ).rowcount
            if changed:
                self.db.execute(
                    "INSERT OR IGNORE INTO broadcast_targets(job,user) SELECT ?,id FROM users WHERE banned=0",
                    (job,),
                )
        return bool(changed)

    def delete_bundle(self, code):
        with self.db:
            self.db.execute("DELETE FROM files WHERE bundle=?", (code,))
            self.db.execute("DELETE FROM bundles WHERE code=?", (code,))

    def execute(self, sql, args=()):
        result = self.db.execute(sql, args)
        self.db.commit()
        return result

    def rows(self, sql, args=()):
        return self.db.execute(sql, args).fetchall()

    def get(self, key, default=None):
        row = self.db.execute(
            "SELECT value FROM settings WHERE key=?", (key,)
        ).fetchone()
        return json.loads(row[0]) if row else default

    def set(self, key, value):
        self.execute(
            "INSERT OR REPLACE INTO settings VALUES(?,?)", (key, json.dumps(value))
        )

    def user(self, uid):
        self.execute(
            "INSERT OR IGNORE INTO users(id,created) VALUES(?,?)", (uid, time.time())
        )
        return self.rows("SELECT * FROM users WHERE id=?", (uid,))[0]

    def bundle(self, title):
        code = secrets.token_urlsafe(18)
        self.execute(
            "INSERT INTO bundles(code,title,created) VALUES(?,?,?)",
            (code, title, time.time()),
        )
        return code

    def log(self, action):
        self.execute(
            "INSERT INTO audit(action,created) VALUES(?,?)", (action, time.time())
        )

    def schedule(self, chat, message, seconds):
        if seconds:
            self.execute(
                "INSERT OR REPLACE INTO deletions(chat,message,due) VALUES(?,?,?)",
                (chat, message, time.time() + seconds),
            )

    def backup(self, path):
        with closing(sqlite3.connect(path)) as target:
            self.db.backup(target)
