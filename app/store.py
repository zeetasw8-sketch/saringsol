"""SQLite store: watchlist + decision log (stdlib sqlite3)."""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone


class Store:
    def __init__(self, path: str | None = None):
        self.path = path or os.environ.get("SARINGSOL_DB", "saringsol.db")
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS watchlist (
                mint TEXT PRIMARY KEY,
                owner TEXT NOT NULL DEFAULT '',
                added_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS decision_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mint TEXT NOT NULL,
                score REAL NOT NULL,
                verdict TEXT NOT NULL,
                hard_flags TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL
            );
            """
        )
        self.conn.commit()

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def add_watch(self, mint: str, owner: str = "") -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO watchlist (mint, owner, added_at) VALUES (?, ?, ?)",
            (mint, owner, self._now()))
        self.conn.commit()

    def list_watch(self, owner: str = "") -> list[dict]:
        rows = self.conn.execute(
            "SELECT mint, owner, added_at FROM watchlist WHERE owner = ? ORDER BY added_at",
            (owner,)).fetchall()
        return [dict(r) for r in rows]

    def log_decision(self, mint: str, score: float, verdict: str, hard_flags: list) -> None:
        self.conn.execute(
            "INSERT INTO decision_log (mint, score, verdict, hard_flags, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (mint, score, verdict, json.dumps(hard_flags), self._now()))
        self.conn.commit()

    def list_log(self, limit: int = 50) -> list[dict]:
        rows = self.conn.execute(
            "SELECT mint, score, verdict, hard_flags, created_at FROM decision_log "
            "ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["hard_flags"] = json.loads(d["hard_flags"])
            out.append(d)
        return out
