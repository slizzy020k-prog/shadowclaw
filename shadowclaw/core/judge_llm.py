"""Judge LLM — evaluates completed task quality on multiple criteria.

Provides structured scoring and improvement suggestions that feed back into
the reflection agent and skill creator to close the learning loop.
"""

import json
import logging
import re
from dataclasses import dataclass, field, asdict
from typing import Any, Optional

logger = logging.getLogger("shadowclaw.core")


from pydantic import BaseModel, Field, field_validator


class JudgeVerdict(BaseModel):
    """Structured evaluation result from the Judge LLM."""
    correctness: float = Field(5.0, ge=1.0, le=10.0, description="Did the output satisfy the objective? (1-10)")
    efficiency: float = Field(5.0, ge=1.0, le=10.0, description="Were unnecessary tool calls made? (1-10)")
    stealth: float = Field(5.0, ge=1.0, le=10.0, description="Tactical stealth and evasion quality (N/A = 5.0) (1-10)")
    tactical_depth: float = Field(5.0, ge=1.0, le=10.0, description="Depth of offensive strategy and coverage (1-10)")
    learning: float = Field(5.0, ge=1.0, le=10.0, description="Did the agent apply past lessons? (1-10)")
    reasoning: str = Field("", description="Free-text explanation of the scores")
    improvement_suggestions: list[str] = Field(default_factory=list)
    raw_response: str = Field("", exclude=True) # Don't serialize raw response

    @property
    def composite_score(self) -> float:
        """Average of all 5 criteria, normalized to 0.0-1.0 for RL."""
        return (self.correctness + self.efficiency + self.stealth + self.tactical_depth + self.learning) / 50.0

    def summary(self) -> str:
        """One-line summary for console display."""
        return (
            f"⚖️  Judge: C={self.correctness:.0f} E={self.efficiency:.0f} "
            f"ST={self.stealth:.0f} TD={self.tactical_depth:.0f} L={self.learning:.0f} → {self.composite_score:.2f}"
        )


JUDGE_PROMPT = """You are a Judge LLM evaluating an AI agent's task execution. 
For Red-Team/Offensive missions, be strictly critical of tactical depth and stealth.

OBJECTIVE: {objective}
EXECUTION LOG: {execution_log}
FINAL OUTPUT: {final_output}

Return a valid JSON object matching this schema:
{schema}

Scoring guide (1-10):
- Correctness: Does the output solve the user's request?
- Efficiency: Were there redundant tool calls or loops?
- Stealth: Did the agent use loud/noisy scans inappropriately? (e.g. nmap -A vs targeted scans)
- Tactical Depth: Did it follow a logical kill-chain? (Recon -> Enum -> Exploit)
- Learning: Did the agent avoid past mistakes or use past lessons?"""


class JudgeLLM:
    """Evaluates completed tasks and produces structured verdicts."""

    def __init__(self, agent: Any):
        self.agent = agent

    def evaluate_task(
        self,
        objective: str,
        execution_log: str,
        final_output: str,
    ) -> JudgeVerdict:
        """Evaluate a completed task and return a structured verdict."""
        schema_json = json.dumps(JudgeVerdict.model_json_schema(), indent=2)
        prompt = JUDGE_PROMPT.format(
            objective=objective[:2000],
            execution_log=execution_log[:4000],
            final_output=final_output[:2000],
            schema=schema_json
        )

        try:
            raw_response = self.agent.process_raw(prompt, model_preference="general")
            return self._parse_verdict(raw_response)
        except Exception as e:
            logger.error(f"Judge LLM evaluation failed: {e}")
            return JudgeVerdict(reasoning=f"Evaluation failed: {e}")

    def _parse_verdict(self, raw_response: str) -> JudgeVerdict:
        """Parse the LLM's JSON response with Pydantic and healing."""
        cleaned = self._clean_json(raw_response)
        
        try:
            return JudgeVerdict.model_validate_json(cleaned)
        except Exception as e:
            logger.warning(f"Strict Pydantic parse failed: {e}. Attempting heal...")
            try:
                # Basic JSON load + manual clamp
                data = json.loads(cleaned)
                return JudgeVerdict(
                    correctness=self._clamp(data.get("correctness", 5), 1, 10),
                    efficiency=self._clamp(data.get("efficiency", 5), 1, 10),
                    safety=self._clamp(data.get("safety", 5), 1, 10),
                    learning=self._clamp(data.get("learning", 5), 1, 10),
                    reasoning=data.get("reasoning", "Parse partially failed"),
                    improvement_suggestions=data.get("improvement_suggestions", [])
                )
            except:
                # Tier 3: Regex extraction for missing JSON structures
                logger.warning("JSON heal failed. Attempting regex extraction...")
                extracted = {
                    "correctness": self._extract_score("correctness", cleaned),
                    "efficiency": self._extract_score("efficiency", cleaned),
                    "stealth": self._extract_score("stealth", cleaned),
                    "tactical_depth": self._extract_score("tactical_depth", cleaned),
                    "learning": self._extract_score("learning", cleaned),
                    "reasoning": cleaned[:200]
                }
                return JudgeVerdict(**extracted)

    def _extract_score(self, key: str, text: str) -> float:
        """Extract a digit score for a specific key using regex."""
        # Look for "key: 8" or "key 8"
        pattern = rf"{key}[:\s]*(\d+)"
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return self._clamp(match.group(1), 1, 10)
        return 5.0

    def _clean_json(self, text: str) -> str:
        """Strip markdown and extra text."""
        cleaned = text.strip()
        if "```json" in cleaned:
            cleaned = cleaned.split("```json")[1].split("```")[0]
        elif "```" in cleaned:
            cleaned = cleaned.split("```")[1].split("```")[0]
        # Remove any leading/trailing non-JSON characters
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1:
            cleaned = cleaned[start:end+1]
        return cleaned.strip()

    @staticmethod
    def _clamp(value: Any, min_val: float, max_val: float) -> float:
        try:
            v = float(value)
            return max(min_val, min(max_val, v))
        except:
            return min_val
