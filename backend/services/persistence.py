import sqlite3, json, os
from typing import List, Any

DB_URL = os.getenv("DB_URL", "sqlite:////app/db/coach.sqlite")
DB_PATH = DB_URL.split("sqlite:///")[-1]

class DB:
    def __init__(self):
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS calls (
            id TEXT PRIMARY KEY,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            company TEXT, contact_name TEXT, contact_role TEXT
        )""")
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS turns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            call_id TEXT, ts REAL, speaker TEXT, text TEXT
        )""")
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS insights (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            call_id TEXT, source_turn INTEGER, intent TEXT,
            pain_points TEXT, objection TEXT, funnel_stage TEXT, confidence REAL
        )""")
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            call_id TEXT, source_turn INTEGER, entity_type TEXT, value TEXT
        )""")
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS coach_outputs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            call_id TEXT, payload TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""")
        self.conn.commit()

    def insert_turn(self, call_id, ts, speaker, text):
        self.conn.execute("INSERT OR IGNORE INTO calls(id) VALUES(?)", (call_id,))
        self.conn.execute("INSERT INTO turns(call_id, ts, speaker, text) VALUES(?,?,?,?)",
                          (call_id, ts, speaker, text))
        self.conn.commit()

    def insert_contact(self, call_id, source_turn, etype, value):
        self.conn.execute("INSERT INTO contacts(call_id, source_turn, entity_type, value) VALUES(?,?,?,?)",
                          (call_id, source_turn, etype, value))
        self.conn.commit()

    def insert_insight(self, call_id, source_turn, intent, pain_points, objection, stage, conf):
        self.conn.execute("""INSERT INTO insights(call_id, source_turn, intent, pain_points, objection, funnel_stage, confidence)
                             VALUES(?,?,?,?,?,?,?)""",
                          (call_id, source_turn, intent, json.dumps(pain_points), objection, stage, conf))
        self.conn.commit()

    def insert_coach_output(self, call_id, payload):
        self.conn.execute("INSERT INTO coach_outputs(call_id, payload) VALUES(?,?)",
                          (call_id, json.dumps(payload, ensure_ascii=False)))
        self.conn.commit()

    def get_last_turns(self, call_id, limit=5):
        cur = self.conn.execute("SELECT speaker, text FROM turns WHERE call_id=? ORDER BY id DESC LIMIT ?",
                                (call_id, limit))
        rows = cur.fetchall()
        rows = rows[::-1]
        return [{"speaker": r[0], "text": r[1]} for r in rows]

    def get_turns(self, call_id):
        cur = self.conn.execute("SELECT ts, speaker, text FROM turns WHERE call_id=? ORDER BY id ASC", (call_id,))
        return [{"ts": r[0], "speaker": r[1], "text": r[2]} for r in cur.fetchall()]

    def get_insights(self, call_id):
        cur = self.conn.execute("SELECT source_turn, intent, pain_points, objection, funnel_stage, confidence FROM insights WHERE call_id=?",
                                (call_id,))
        res = []
        for r in cur.fetchall():
            res.append({
                "source_turn": r[0], "intent": r[1], "pain_points": json.loads(r[2] or "[]"),
                "objection": r[3], "funnel_stage": r[4], "confidence": r[5]
            })
        return res

    def get_contacts(self, call_id):
        cur = self.conn.execute("SELECT entity_type, value FROM contacts WHERE call_id=?", (call_id,))
        return [{"type": r[0], "value": r[1]} for r in cur.fetchall()]

    def get_coach_outputs(self, call_id):
        cur = self.conn.execute("SELECT payload, created_at FROM coach_outputs WHERE call_id=?", (call_id,))
        return [{"payload": json.loads(r[0]), "created_at": r[1]} for r in cur.fetchall()]
