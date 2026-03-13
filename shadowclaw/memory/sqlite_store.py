"""SQLite structured storage — conversations, command logs, scrape metadata, sessions."""

import json
import logging
import sqlite3
from pathlib import Path
from typing import Any

from ..utils.helpers import timestamp_now

logger = logging.getLogger("shadowclaw.memory")


class SQLiteStore:
    """Structured storage backed by SQLite."""

    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path).expanduser()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._create_tables()
        logger.info(f"SQLite database at {self.db_path}")

    def _create_tables(self):
        cursor = self.conn.cursor()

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

        self.conn.commit()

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
        self.conn.execute(
            """INSERT INTO conversations (session_id, role, content, tool_calls, tool_call_id, model_used, timestamp)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                session_id,
                role,
                content,
                json.dumps(tool_calls) if tool_calls else None,
                tool_call_id,
                model_used,
                timestamp_now(),
            ),
        )
        self.conn.commit()

    def get_conversation(self, session_id: str, limit: int = 50) -> list[dict]:
        """Get recent messages for a session."""
        rows = self.conn.execute(
            """SELECT role, content, tool_calls, tool_call_id, model_used, timestamp
               FROM conversations
               WHERE session_id = ?
               ORDER BY id DESC
               LIMIT ?""",
            (session_id, limit),
        ).fetchall()

        messages = []
        for row in reversed(rows):
            msg: dict[str, Any] = {"role": row["role"]}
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
        self.conn.execute(
            """INSERT INTO command_logs (session_id, command, output, exit_code, approved, timestamp)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (session_id, command, output, exit_code, int(approved), timestamp_now()),
        )
        self.conn.commit()

    def get_command_history(self, session_id: str, limit: int = 20) -> list[dict]:
        """Get recent command logs."""
        rows = self.conn.execute(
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
        self.conn.execute(
            """INSERT INTO scrape_logs (session_id, url, title, content_length, status, qdrant_id, timestamp)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (session_id, url, title, content_length, status, qdrant_id, timestamp_now()),
        )
        self.conn.commit()

    def get_scrape_history(self, session_id: str | None = None, limit: int = 20) -> list[dict]:
        """Get recent scrape logs, optionally filtered by session."""
        if session_id:
            rows = self.conn.execute(
                """SELECT url, title, content_length, status, timestamp
                   FROM scrape_logs WHERE session_id = ? ORDER BY id DESC LIMIT ?""",
                (session_id, limit),
            ).fetchall()
        else:
            rows = self.conn.execute(
                """SELECT url, title, content_length, status, timestamp
                   FROM scrape_logs ORDER BY id DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(r) for r in reversed(rows)]

    # ── Sessions ──────────────────────────────────────────

    def create_session(self, session_id: str):
        """Create a new session."""
        now = timestamp_now()
        self.conn.execute(
            """INSERT OR REPLACE INTO sessions (id, started_at, last_active, message_count)
               VALUES (?, ?, ?, 0)""",
            (session_id, now, now),
        )
        self.conn.commit()

    def update_session(self, session_id: str):
        """Update session last_active and message count."""
        self.conn.execute(
            """UPDATE sessions SET last_active = ?, message_count = message_count + 1
               WHERE id = ?""",
            (timestamp_now(), session_id),
        )
        self.conn.commit()

    def session_exists(self, session_id: str) -> bool:
        """Check if a session exists."""
        row = self.conn.execute(
            "SELECT 1 FROM sessions WHERE id = ?", (session_id,)
        ).fetchone()
        return row is not None

    def delete_session(self, session_id: str):
        """Delete a session and its associated data."""
        self.conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        self.conn.execute("DELETE FROM conversations WHERE session_id = ?", (session_id,))
        self.conn.execute("DELETE FROM command_logs WHERE session_id = ?", (session_id,))
        self.conn.execute("DELETE FROM scrape_logs WHERE session_id = ?", (session_id,))
        self.conn.commit()

    # ── Search / Recall ─────────────────────────────────────

    def search_conversations(self, query: str, limit: int = 20) -> list[dict]:
        """Search ALL conversations across ALL sessions for a keyword."""
        rows = self.conn.execute(
            """SELECT session_id, role, content, model_used, timestamp
               FROM conversations
               WHERE content LIKE ?
               ORDER BY id DESC
               LIMIT ?""",
            (f"%{query}%", limit),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_all_sessions(self, limit: int = 20) -> list[dict]:
        """List all past sessions."""
        rows = self.conn.execute(
            """SELECT id, started_at, last_active, message_count
               FROM sessions
               ORDER BY last_active DESC
               LIMIT ?""",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_session_messages(self, session_id: str, limit: int = 50) -> list[dict]:
        """Get messages from ANY session (not just current)."""
        rows = self.conn.execute(
            """SELECT role, content, model_used, timestamp
               FROM conversations
               WHERE session_id = ? AND content IS NOT NULL
               ORDER BY id ASC
               LIMIT ?""",
            (session_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]

    def close(self):
        self.conn.close()
