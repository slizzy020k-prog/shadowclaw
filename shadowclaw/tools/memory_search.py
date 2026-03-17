"""Memory search — lets the agent search and recall past conversations and sessions."""

import json
import logging
from typing import Any

logger = logging.getLogger("shadowclaw.tools")


# ═══════════════════════════════════════════════════════════
# Tool definitions
# ═══════════════════════════════════════════════════════════

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "search_memory",
            "description": (
                "Search your memory for past conversations, commands, and data. "
                "Use this when the user asks you to recall, remember, or reference something "
                "from a previous conversation or session. Searches across ALL sessions. "
                "Use search_type 'fts' for ranked full-text search (recommended)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query — keyword or phrase to find in past conversations",
                    },
                    "search_type": {
                        "type": "string",
                        "enum": ["fts", "conversations", "sessions", "commands", "all"],
                        "description": "Type of memory to search. 'fts' = ranked full-text search (default, recommended). 'all' = legacy keyword search across everything.",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Max results to return (default: 20)",
                    },
                    "summarize": {
                        "type": "boolean",
                        "description": "If true, send top results to the LLM for a concise summary (default: false)",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "recall_session",
            "description": (
                "Recall the full conversation from a specific past session by its ID. "
                "Use search_memory first to find the session ID, then use this to read the full conversation."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "session_id": {
                        "type": "string",
                        "description": "Session ID to recall (get this from search_memory results)",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Max messages to return (default: 50)",
                    },
                },
                "required": ["session_id"],
            },
        },
    },
]


# ═══════════════════════════════════════════════════════════
# Implementation
# ═══════════════════════════════════════════════════════════

def search_memory(
    query: str,
    search_type: str = "fts",
    limit: int = 20,
    summarize: bool = False,
    sqlite_store=None,
    rag_pipeline=None,
    agent=None,
    **kwargs,
) -> str:
    """Search memory across conversations, commands, and RAG store."""
    if not sqlite_store:
        return "Error: Memory store not initialized."

    results_parts = []

    # FTS5 ranked full-text search (preferred path)
    if search_type == "fts":
        fts_results = sqlite_store.search_fts(query, limit=limit)
        if fts_results:
            results_parts.append(f"🔍 Found {len(fts_results)} ranked matches (FTS5):\n")
            for r in fts_results:
                session = r.get("session_id", "?")
                role = r.get("role", "?")
                snippet = r.get("snippet", "")
                ts = r.get("timestamp", "?")
                results_parts.append(f"  [{ts}] Session {session} | {role}: {snippet}")

            # Optional LLM summarization of top results
            if summarize and agent and hasattr(agent, "process_raw"):
                try:
                    raw_text = "\n".join([r.get("snippet", "") for r in fts_results[:5]])
                    summary = agent.process_raw(
                        f"Summarize these past conversation excerpts concisely in 2-3 sentences:\n\n{raw_text}"
                    )
                    results_parts.append(f"\n📋 Summary: {summary}")
                except Exception as e:
                    logger.debug(f"LLM summarization failed: {e}")
        else:
            results_parts.append("🔍 No FTS5 matches found.")
        return "\n".join(results_parts)

    # Search conversations in SQLite (legacy LIKE)
    if search_type in ("conversations", "all"):
        convos = sqlite_store.search_conversations(query, limit=limit)
        if convos:
            results_parts.append(f"📝 Found {len(convos)} conversation matches:\n")
            for c in convos:
                role = c.get("role", "?")
                content = c.get("content", "")[:200]
                session = c.get("session_id", "?")
                ts = c.get("timestamp", "?")
                results_parts.append(f"  [{ts}] Session {session} | {role}: {content}")
        else:
            results_parts.append("📝 No conversation matches found.")

    # List sessions
    if search_type in ("sessions", "all"):
        sessions = sqlite_store.get_all_sessions(limit=limit)
        if sessions:
            results_parts.append(f"\n📋 {len(sessions)} past sessions:")
            for s in sessions:
                sid = s.get("id", "?")
                started = s.get("started_at", "?")
                count = s.get("message_count", 0)
                results_parts.append(f"  • Session {sid} — started {started}, {count} messages")
        else:
            results_parts.append("\n📋 No past sessions found.")

    # Search command history
    if search_type in ("commands", "all"):
        cmds = sqlite_store.search_conversations(query, limit=limit)
        cmd_matches = [c for c in cmds if c.get("role") == "tool"]
        if cmd_matches:
            results_parts.append(f"\n🔧 Found {len(cmd_matches)} tool/command matches:")
            for c in cmd_matches[:10]:
                content = c.get("content", "")[:300]
                results_parts.append(f"  {content}")

    # Search RAG (semantic search in Qdrant)
    if rag_pipeline and search_type in ("all",):
        try:
            rag_results = rag_pipeline.retrieve(query, top_k=5)
            if rag_results:
                results_parts.append(f"\n🧠 Found {len(rag_results)} semantic matches in vector memory:")
                for r in rag_results:
                    text = r.get("payload", {}).get("text", "")[:200]
                    score = r.get("score", 0)
                    source = r.get("source_collection", "?")
                    results_parts.append(f"  [{source} | score={score:.2f}] {text}")
        except Exception as e:
            logger.debug(f"RAG search skipped: {e}")

    return "\n".join(results_parts) if results_parts else "No results found."


def recall_session(
    session_id: str,
    limit: int = 50,
    sqlite_store=None,
    **kwargs,
) -> str:
    """Recall the full conversation from a past session."""
    if not sqlite_store:
        return "Error: Memory store not initialized."

    messages = sqlite_store.get_session_messages(session_id, limit=limit)
    if not messages:
        return f"No messages found for session '{session_id}'. Use search_memory to find valid session IDs."

    lines = [f"📜 Session {session_id} — {len(messages)} messages:\n"]
    for m in messages:
        role = m.get("role", "?")
        content = m.get("content", "")
        ts = m.get("timestamp", "")
        model = m.get("model_used", "")
        prefix = f"[{ts}]" if ts else ""
        model_tag = f" ({model})" if model else ""
        # Truncate very long messages
        if len(content) > 500:
            content = content[:500] + "..."
        lines.append(f"  {prefix} {role}{model_tag}: {content}")

    return "\n".join(lines)


# ── Tool dispatcher ───────────────────────────────────────

TOOL_HANDLERS = {
    "search_memory": search_memory,
    "recall_session": recall_session,
}


__all__ = ["TOOL_SCHEMAS", "TOOL_HANDLERS"]
