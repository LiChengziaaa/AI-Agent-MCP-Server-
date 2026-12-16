"""Application tracker backed by SQLite (standard library only).

Keeps a deduplicated ledger of applications so the agent can answer
"what should I follow up today?" instead of re-applying to the same job.
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from pathlib import Path

STATUSES = ["已投递", "已回复", "已发简历", "面试中", "已拿offer", "已婉拒", "已放弃"]


class Tracker:
    def __init__(self, db_path: str | Path = "applications.db"):
        self.db_path = str(db_path)
        self._init()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init(self) -> None:
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS applications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    company TEXT NOT NULL,
                    role TEXT NOT NULL,
                    platform TEXT DEFAULT '',
                    score INTEGER,
                    status TEXT DEFAULT '已投递',
                    applied_on TEXT NOT NULL,
                    follow_up_on TEXT,
                    note TEXT DEFAULT '',
                    UNIQUE(company, role)
                )""")

    def add(self, company: str, role: str, platform: str = "",
            score: int | None = None, note: str = "",
            applied_on: str | None = None) -> dict:
        applied = applied_on or date.today().isoformat()
        follow = (date.fromisoformat(applied) + timedelta(days=3)).isoformat()
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT OR IGNORE INTO applications"
                " (company, role, platform, score, applied_on, follow_up_on, note)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (company, role, platform, score, applied, follow, note))
            created = cur.rowcount > 0
        return {"created": created, "company": company, "role": role,
                "follow_up_on": follow,
                "message": "已记录" if created else "该公司岗位已在台账中，未重复记录"}

    def update_status(self, company: str, role: str, status: str, note: str = "") -> dict:
        if status not in STATUSES:
            raise ValueError(f"status 必须是 {STATUSES} 之一")
        with self._conn() as conn:
            cur = conn.execute(
                "UPDATE applications SET status = ?, note = CASE WHEN ? = '' THEN note ELSE ? END"
                " WHERE company = ? AND role = ?",
                (status, note, note, company, role))
            updated = cur.rowcount > 0
        return {"updated": updated, "company": company, "role": role, "status": status}

    def list(self, status: str | None = None) -> list[dict]:
        sql = "SELECT * FROM applications"
        params: tuple = ()
        if status:
            sql += " WHERE status = ?"
            params = (status,)
        sql += " ORDER BY applied_on DESC, id DESC"
        with self._conn() as conn:
            return [dict(r) for r in conn.execute(sql, params)]

    def due_followups(self, today: str | None = None) -> list[dict]:
        today = today or date.today().isoformat()
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM applications WHERE follow_up_on <= ?"
                " AND status IN ('已投递', '已回复', '已发简历')"
                " ORDER BY follow_up_on", (today,))
            return [dict(r) for r in rows]

    def stats(self) -> dict:
        with self._conn() as conn:
            total = conn.execute("SELECT COUNT(*) c FROM applications").fetchone()["c"]
            by_status = {r["status"]: r["c"] for r in conn.execute(
                "SELECT status, COUNT(*) c FROM applications GROUP BY status")}
            replied = sum(by_status.get(s, 0) for s in
                          ("已回复", "已发简历", "面试中", "已拿offer", "已婉拒"))
        return {"total": total, "by_status": by_status,
                "reply_rate": round(replied / total, 3) if total else 0.0}
