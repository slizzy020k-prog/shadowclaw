"""Reflection Agent — distills tactical lessons from past interaction logs."""

import logging
import json
from typing import Any


from ..memory.sqlite_store import SQLiteStore
from ..memory.rag import RAGPipeline

logger = logging.getLogger("shadowclaw.core")

class ReflectionAgent:
    """Standalone agent that reviews logs to distill tactical lessons."""

    def __init__(self, main_agent: Any):
        self.main_agent = main_agent
        self.sqlite = main_agent.sqlite
        self.rag = main_agent.rag
        self.collection = "shadowclaw_lessons"

    def reflect_on_sessions(self, limit_sessions: int = 5):
        """Review recent sessions and extract tactical lessons."""
        sessions = self.sqlite.get_all_sessions(limit=limit_sessions)
        if not sessions:
            logger.info("No sessions found to reflect on.")
            return

        logger.info(f"Reflecting on {len(sessions)} recent sessions...")
        
        for session in sessions:
            session_id = session["id"]
            messages = self.sqlite.get_session_messages(session_id)
            if not messages:
                continue

            # Format the conversation for the LLM
            history_text = "\n".join([f"{m['role']}: {m['content']}" for m in messages if m['content']])
            
            # Ask the LLM to extract lessons
            prompt = f"""
Analyze the following interaction history between a security agent (ShadowClaw) and a user.
Extract TACTICAL LESSONS or RULES that the agent should remember for future similar tasks.

Focus on:
1. Tool failures and how they were resolved.
2. Best practices for specific environments (e.g., website-specific scraping tips).
3. Risks encountered and avoided.
4. Successful command patterns.

Format your output as a series of standalone "Lessons" (one per line).
Each lesson should be concise (e.g., "When scraping bot.sannysoft.com, always use the Scrapling engine with stealth enabled.").

Interaction History:
---
{history_text}
---

Extracted Lessons:
"""
            # Use the main agent's LLM to process this
            try:
                # We use the internal process but bypass tool registration etc.
                response = self.main_agent.process_raw(prompt, model_preference="general")
                lessons = [l.strip("- ") for l in response.strip().split("\n") if len(l.strip()) > 10]
                
                if lessons:
                    logger.info(f"Extracted {len(lessons)} lessons from session {session_id}")
                    for lesson in lessons:
                        # Store in Qdrant lessons collection
                        self.rag.store(
                            text=lesson,
                            collection=self.collection,
                            metadata={
                                "session_id": session_id,
                                "type": "tactical_lesson",
                                "timestamp": session["last_active"]
                            }
                        )
                
            except Exception as e:
                logger.error(f"Failed to reflect on session {session_id}: {e}")

    def get_tactical_context(self, query: str) -> str:
        """Retrieve relevant tactical lessons for a given query/task."""
        lessons = self.rag.retrieve(query, collections=[self.collection], top_k=3)
        if not lessons:
            return ""

        context = "\n".join([f"- {r['payload']['text']}" for r in lessons])
        return f"\n\n── Tactical Lessons from Past Sessions ────────\n{context}\n"
