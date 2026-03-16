"""Skill Consultant — provides access to agentic methodologies and skills."""

import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger("shadowclaw.tools")

# ═══════════════════════════════════════════════════════════
# Tool definitions
# ═══════════════════════════════════════════════════════════

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "consult_skill",
            "description": "Consult the Superpowers skills library for a specific agentic methodology (e.g., TDD, systematic-debugging, brainstorming).",
            "parameters": {
                "type": "object",
                "properties": {
                    "skill_name": {
                        "type": "string", 
                        "description": "Name of the skill to consult (e.g., 'test-driven-development', 'systematic-debugging', 'writing-plans')"
                    },
                },
                "required": ["skill_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_skills",
            "description": "List all available agentic skills and methodologies in the Superpowers library.",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
]

# ═══════════════════════════════════════════════════════════
# Tool implementations
# ═══════════════════════════════════════════════════════════

def consult_skill(skill_name: str, **kwargs) -> str:
    """Read and return the content of a specific skill's SKILL.md."""
    # Skills are stored in _agent/skills/ relative to project root
    # We'll use a robust path resolution
    base_dir = Path(__file__).parent.parent.parent / "_agent" / "skills"
    
    # Try exact match, then fuzzy match (hyphens/underscores)
    skill_path = base_dir / skill_name / "SKILL.md"
    
    if not skill_path.exists():
        # Try alternate naming
        alt_name = skill_name.replace("_", "-")
        skill_path = base_dir / alt_name / "SKILL.md"
        
    if not skill_path.exists():
        alt_name = skill_name.replace("-", "_")
        skill_path = base_dir / alt_name / "SKILL.md"

    if not skill_path.exists():
        available = [d.name for d in base_dir.iterdir() if d.is_dir()]
        return f"Error: Skill '{skill_name}' not found. Available skills: {', '.join(available)}"

    try:
        content = skill_path.read_text(encoding="utf-8")
        return f"── SUPERPOWER SKILL: {skill_name} ──\n\n{content}"
    except Exception as e:
        return f"Error reading skill {skill_name}: {e}"

def list_skills(**kwargs) -> str:
    """List all available skills in the library."""
    base_dir = Path(__file__).parent.parent.parent / "_agent" / "skills"
    if not base_dir.exists():
        return "Error: Skills library not found at _agent/skills/"

    try:
        skills = [d.name for d in sorted(base_dir.iterdir()) if d.is_dir()]
        if not skills:
            return "The skills library is currently empty."
        
        return "═══ SUPERPOWERS SKILLS LIBRARY ═══\n" + "\n".join([f"• {s}" for s in skills])
    except Exception as e:
        return f"Error listing skills: {e}"

# ── Tool dispatcher ───────────────────────────────────────

TOOL_HANDLERS = {
    "consult_skill": consult_skill,
    "list_skills": list_skills,
}

__all__ = ["TOOL_SCHEMAS", "TOOL_HANDLERS"]
