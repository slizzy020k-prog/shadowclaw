"""SQLite structured storage — conversations, command logs, scrape metadata, sessions."""

import json
import logging
import sqlite3
import threading
import contextlib
from pathlib import Path
from typing import Any

# Use absolute import to avoid relative import issues
try:
    from shadowclaw.utils.helpers import timestamp_now
except ImportError:
    import time
    def timestamp_now():
        return time.strftime("%Y-%m-%d %H:%M:%S")

logger = logging.getLogger("shadowclaw.memory")


class SQLiteStore:
    """Structured storage backed by SQLite (Thread-Safe)."""

    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path).expanduser()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._create_tables()
        logger.info(f"SQLite database ready at {self.db_path}")

    @contextlib.contextmanager
    def _get_conn(self):
        """Context manager for a fresh, locked connection."""
        with self._lock:
            conn = sqlite3.connect(str(self.db_path), timeout=30)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
            finally:
                conn.close()

    def _create_tables(self):
        with self._get_conn() as conn:
            cursor = conn.cursor()

            # Conversations
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT,
                    tool_calls TEXT,
                    tool_call_id TEXT,
                    model_used TEXT,
                    timestamp TEXT NOT NULL
                )
            """)

            # Command execution logs
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS command_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    command TEXT NOT NULL,
                    output TEXT,
                    exit_code INTEGER,
                    approved INTEGER DEFAULT 0,
                    timestamp TEXT NOT NULL
                )
            """)

            # Scrape results metadata
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS scrape_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    url TEXT NOT NULL,
                    title TEXT,
                    content_length INTEGER,
                    status TEXT,
                    qdrant_id TEXT,
                    timestamp TEXT NOT NULL
                )
            """)

            # Sessions
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    started_at TEXT NOT NULL,
                    last_active TEXT NOT NULL,
                    message_count INTEGER DEFAULT 0
                )
            """)

            # FTS5 full-text search index (standalone — we control indexing)
            cursor.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS conversations_fts USING fts5(
                    content,
                    session_id UNINDEXED,
                    role UNINDEXED,
                    timestamp UNINDEXED
                )
            """)
            conn.commit()

    # ── Conversations ─────────────────────────────────────

    def save_message(
        self,
        session_id: str,
        role: str,
        content: str | None = None,
        tool_calls: list[dict] | None = None,
        tool_call_id: str | None = None,
        model_used: str | None = None,
    ):
        """Save a conversation message."""
        ts = timestamp_now()
        with self._get_conn() as conn:
            cursor = conn.execute(
                """INSERT INTO conversations (session_id, role, content, tool_calls, tool_call_id, model_used, timestamp)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    session_id,
                    role,
                    content,
                    json.dumps(tool_calls) if tool_calls else None,
                    tool_call_id,
                    model_used,
                    ts,
                ),
            )
            # Populate FTS5 index for searchable text content
            if content:
                row_id = cursor.lastrowid
                try:
                    conn.execute(
                        """INSERT INTO conversations_fts(rowid, content, session_id, role, timestamp)
                           VALUES (?, ?, ?, ?, ?)""",
                        (row_id, content, session_id, role, ts),
                    )
                except Exception:
                    pass  # FTS insert failure is non-fatal
            conn.commit()

    def get_conversation(self, session_id: str, limit: int = 50) -> list[dict]:
        """Get recent messages for a session."""
        with self._get_conn() as conn:
            rows = conn.execute(
                """SELECT role, content, tool_calls, tool_call_id, model_used, timestamp
                   FROM conversations
                   WHERE session_id = ?
                   ORDER BY id ASC
                   LIMIT ?""",
                (session_id, limit),
            ).fetchall()

            messages = []
            for row in rows:
                msg = {"role": row["role"], "model_used": row["model_used"], "timestamp": row["timestamp"]}
                if row["content"]:
                    msg["content"] = row["content"]
                if row["tool_calls"]:
                    msg["tool_calls"] = json.loads(row["tool_calls"])
                    msg["content"] = None
                if row["tool_call_id"]:
                    msg["tool_call_id"] = row["tool_call_id"]
                messages.append(msg)
            return messages

    # ── Command Logs ──────────────────────────────────────

    def log_command(
        self,
        session_id: str,
        command: str,
        output: str = "",
        exit_code: int = 0,
        approved: bool = True,
    ):
        """Log a command execution."""
        with self._get_conn() as conn:
            conn.execute(
                """INSERT INTO command_logs (session_id, command, output, exit_code, approved, timestamp)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (session_id, command, output, exit_code, int(approved), timestamp_now()),
            )
            conn.commit()

    def get_command_history(self, session_id: str, limit: int = 20) -> list[dict]:
        """Get recent command logs."""
        with self._get_conn() as conn:
            rows = conn.execute(
                """SELECT command, output, exit_code, approved, timestamp
                   FROM command_logs
                   WHERE session_id = ?
                   ORDER BY id DESC
                   LIMIT ?""",
                (session_id, limit),
            ).fetchall()
            return [dict(r) for r in reversed(rows)]

    # ── Scrape Logs ───────────────────────────────────────

    def log_scrape(
        self,
        session_id: str,
        url: str,
        title: str = "",
        content_length: int = 0,
        status: str = "success",
        qdrant_id: str = "",
    ):
        """Log a web scrape."""
        with self._get_conn() as conn:
            conn.execute(
                """INSERT INTO scrape_logs (session_id, url, title, content_length, status, qdrant_id, timestamp)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (session_id, url, title, content_length, status, qdrant_id, timestamp_now()),
            )
            conn.commit()

    def get_scrape_history(self, session_id: str | None = None, limit: int = 20) -> list[dict]:
        """Get recent scrape logs, optionally filtered by session."""
        with self._get_conn() as conn:
            if session_id:
                rows = conn.execute(
                    """SELECT url, title, content_length, status, timestamp
                       FROM scrape_logs WHERE session_id = ? ORDER BY id DESC LIMIT ?""",
                    (session_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """SELECT url, title, content_length, status, timestamp
                       FROM scrape_logs ORDER BY id DESC LIMIT ?""",
                    (limit,),
                ).fetchall()
            return [dict(r) for r in reversed(rows)]

    # ── Sessions ──────────────────────────────────────────

    def create_session(self, session_id: str):
        """Create a new session."""
        now = timestamp_now()
        with self._get_conn() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO sessions (id, started_at, last_active, message_count)
                   VALUES (?, ?, ?, 0)""",
                (session_id, now, now),
            )
            conn.commit()

    def update_session(self, session_id: str):
        """Update session last_active and message count."""
        with self._get_conn() as conn:
            conn.execute(
                """UPDATE sessions SET last_active = ?, message_count = message_count + 1
                   WHERE id = ?""",
                (timestamp_now(), session_id),
            )
            conn.commit()

    def session_exists(self, session_id: str) -> bool:
        """Check if a session exists."""
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT 1 FROM sessions WHERE id = ?", (session_id,)
            ).fetchone()
            return row is not None

    def delete_session(self, session_id: str):
        """Delete a session and its associated data."""
        with self._get_conn() as conn:
            conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
            conn.execute("DELETE FROM conversations WHERE session_id = ?", (session_id,))
            conn.execute("DELETE FROM command_logs WHERE session_id = ?", (session_id,))
            conn.execute("DELETE FROM scrape_logs WHERE session_id = ?", (session_id,))
            conn.commit()

    # ── Search / Recall ─────────────────────────────────────

    def search_conversations(self, query: str, limit: int = 20) -> list[dict]:
        """Search ALL conversations across ALL sessions for a keyword (legacy LIKE fallback)."""
        with self._get_conn() as conn:
            rows = conn.execute(
                """SELECT session_id, role, content, model_used, timestamp
                   FROM conversations
                   WHERE content LIKE ?
                   ORDER BY id DESC
                   LIMIT ?""",
                (f"%{query}%", limit),
            ).fetchall()
            return [dict(r) for r in rows]

    def search_fts(self, query: str, limit: int = 20) -> list[dict]:
        """Full-text search using FTS5 — ranked results with snippet highlighting."""
        with self._get_conn() as conn:
            try:
                rows = conn.execute(
                    """SELECT
                           session_id,
                           role,
                           snippet(conversations_fts, 0, '>>>', '<<<', '...', 64) AS snippet,
                           timestamp,
                           rank
                       FROM conversations_fts
                       WHERE conversations_fts MATCH ?
                       ORDER BY rank
                       LIMIT ?""",
                    (query, limit),
                ).fetchall()
                return [dict(r) for r in rows]
            except Exception as e:
                logger.warning(f"FTS5 search failed, falling back to LIKE: {e}")
                return self.search_conversations(query, limit=limit)

    def rebuild_fts_index(self):
        """One-time rebuild of the FTS5 index from existing conversation data."""
        with self._get_conn() as conn:
            try:
                # Clear existing FTS data
                conn.execute("DELETE FROM conversations_fts")
                # Re-populate from conversations table
                conn.execute("""
                    INSERT INTO conversations_fts(rowid, content, session_id, role, timestamp)
                    SELECT id, content, session_id, role, timestamp
                    FROM conversations
                    WHERE content IS NOT NULL
                """)
                conn.commit()
                count = conn.execute("SELECT COUNT(*) FROM conversations_fts").fetchone()[0]
                logger.info(f"FTS5 index rebuilt with {count} entries.")
                return count
            except Exception as e:
                logger.error(f"FTS5 rebuild failed: {e}")
                return 0

    def get_all_sessions(self, limit: int = 20) -> list[dict]:
        """List all past sessions."""
        with self._get_conn() as conn:
            rows = conn.execute(
                """SELECT id, started_at, last_active, message_count
                   FROM sessions
                   ORDER BY last_active DESC
                   LIMIT ?""",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_session_messages(self, session_id: str, limit: int = 50) -> list[dict]:
        """Get messages from ANY session (not just current)."""
        with self._get_conn() as conn:
            rows = conn.execute(
                """SELECT role, content, model_used, timestamp
                   FROM conversations
                   WHERE session_id = ? AND content IS NOT NULL
                   ORDER BY id ASC
                   LIMIT ?""",
                (session_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    def close(self):
        """No-op in this pattern as connections are closed per-operation."""
        pass
