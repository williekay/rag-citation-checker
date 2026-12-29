"""SQLite repository: source documents and check history."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import time

from .errors import NotFoundError, ValidationError

_SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id TEXT PRIMARY KEY,
    text TEXT NOT NULL,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS checks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL NOT NULL,
    answer TEXT NOT NULL,
    answer_hash TEXT NOT NULL,
    threshold REAL NOT NULL,
    total INTEGER NOT NULL,
    supported INTEGER NOT NULL,
    support_rate REAL NOT NULL,
    summary_json TEXT NOT NULL,
    claims_json TEXT NOT NULL
);
"""


class CheckerRepository:
    def __init__(self, path=":memory:"):
        self.path = path
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.executescript(_SCHEMA)
            self._conn.commit()

    def close(self):
        with self._lock:
            self._conn.close()

    # -- documents -----------------------------------------------------------
    def upsert_document(self, doc_id, text, now=None):
        now = time.time() if now is None else now
        with self._lock:
            existed = self._conn.execute(
                "SELECT 1 FROM documents WHERE doc_id = ?", (doc_id,)).fetchone()
            self._conn.execute(
                "INSERT INTO documents (doc_id, text, created_at, updated_at)"
                " VALUES (?, ?, ?, ?)"
                " ON CONFLICT(doc_id) DO UPDATE SET text = excluded.text,"
                " updated_at = excluded.updated_at",
                (doc_id, text, now, now))
            self._conn.commit()
            return existed is None

    def get_document(self, doc_id):
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM documents WHERE doc_id = ?", (doc_id,)).fetchone()
        if row is None:
            raise NotFoundError(f"unknown document: {doc_id}")
        return dict(row)

    def delete_document(self, doc_id):
        with self._lock:
            cur = self._conn.execute(
                "DELETE FROM documents WHERE doc_id = ?", (doc_id,))
            self._conn.commit()
            return cur.rowcount > 0

    def list_documents(self, limit=50, offset=0, search=None):
        if limit <= 0 or offset < 0:
            raise ValidationError("limit must be positive and offset non-negative")
        where, params = "", []
        if search:
            where = "WHERE doc_id LIKE ? OR text LIKE ?"
            params = [f"%{search}%", f"%{search}%"]
        with self._lock:
            total = self._conn.execute(
                f"SELECT COUNT(*) FROM documents {where}", params).fetchone()[0]
            rows = self._conn.execute(
                f"SELECT doc_id, length(text) AS chars, created_at, updated_at"
                f" FROM documents {where} ORDER BY doc_id LIMIT ? OFFSET ?",
                [*params, limit, offset]).fetchall()
        return {"items": [dict(r) for r in rows], "total": total,
                "limit": limit, "offset": offset}

    def all_documents(self):
        with self._lock:
            rows = self._conn.execute(
                "SELECT doc_id, text FROM documents").fetchall()
        return {row["doc_id"]: row["text"] for row in rows}

    # -- check history ---------------------------------------------------------
    def save_check(self, answer, report, threshold, now=None):
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO checks (created_at, answer, answer_hash, threshold,"
                " total, supported, support_rate, summary_json, claims_json)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (time.time() if now is None else now, answer,
                 hashlib.sha256(answer.encode()).hexdigest(), threshold,
                 report.total, report.supported, report.support_rate,
                 json.dumps(report.summary()),
                 json.dumps([c.to_dict() for c in report.claims])))
            self._conn.commit()
            return cur.lastrowid

    def list_checks(self, limit=20, offset=0, min_support_rate=None):
        if limit <= 0 or offset < 0:
            raise ValidationError("limit must be positive and offset non-negative")
        where, params = "", []
        if min_support_rate is not None:
            where, params = "WHERE support_rate >= ?", [min_support_rate]
        with self._lock:
            total = self._conn.execute(
                f"SELECT COUNT(*) FROM checks {where}", params).fetchone()[0]
            rows = self._conn.execute(
                f"SELECT id, created_at, threshold, total, supported,"
                f" support_rate FROM checks {where} ORDER BY id DESC"
                f" LIMIT ? OFFSET ?", [*params, limit, offset]).fetchall()
        return {"items": [dict(r) for r in rows], "total": total,
                "limit": limit, "offset": offset}

    def get_check(self, check_id):
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM checks WHERE id = ?", (check_id,)).fetchone()
        if row is None:
            raise NotFoundError(f"unknown check id: {check_id}")
        return {"id": row["id"], "created_at": row["created_at"],
                "answer": row["answer"], "threshold": row["threshold"],
                "summary": json.loads(row["summary_json"]),
                "claims": json.loads(row["claims_json"])}

    def counts(self):
        with self._lock:
            documents = self._conn.execute(
                "SELECT COUNT(*) FROM documents").fetchone()[0]
            checks = self._conn.execute(
                "SELECT COUNT(*) FROM checks").fetchone()[0]
            avg = self._conn.execute(
                "SELECT AVG(support_rate) FROM checks").fetchone()[0]
        return {"documents": documents, "checks": checks,
                "avg_support_rate": round(avg, 4) if avg is not None else None}
