"""Skill Creator — autonomous skill creation, patching, and management.

Allows the agent to create/update/delete its own reusable skills (procedural memory).
Agent-created skills live under _agent/skills/agent-created/ to separate them from
human-authored skills.
"""

import logging
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger("shadowclaw.tools")

# Base directory for agent-created skills
AGENT_SKILLS_DIR = Path(__file__).parent.parent.parent / "_agent" / "skills" / "agent-created"

# ═══════════════════════════════════════════════════════════
# Tool definitions
# ═══════════════════════════════════════════════════════════

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "create_skill",
            "description": (
                "Create a new reusable skill from a successful workflow. "
                "Use this after completing a complex task (5+ tool calls) to save the approach "
                "as a SKILL.md for future reuse. The skill will be saved under _agent/skills/agent-created/."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Skill name in kebab-case (e.g., 'nmap-service-enum', 'docker-cleanup')",
                    },
                    "content": {
                        "type": "string",
                        "description": "Full SKILL.md content in markdown with YAML frontmatter (name, description) and detailed instructions",
                    },
                    "category": {
                        "type": "string",
                        "description": "Optional category for organization (e.g., 'recon', 'exploit', 'devops')",
                    },
                },
                "required": ["name", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "patch_skill",
            "description": (
                "Surgically update an existing skill by replacing specific text. "
                "Use this when you discover a better approach during a task and want to "
                "improve an existing skill. More token-efficient than full replacement."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Skill name to patch (e.g., 'nmap-service-enum')",
                    },
                    "old_text": {
                        "type": "string",
                        "description": "Exact text to find and replace in the skill",
                    },
                    "new_text": {
                        "type": "string",
                        "description": "Replacement text",
                    },
                },
                "required": ["name", "old_text", "new_text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_skill",
            "description": (
                "Delete an agent-created skill. Only works on skills under "
                "_agent/skills/agent-created/ — cannot delete human-authored skills."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Skill name to delete",
                    },
                },
                "required": ["name"],
            },
        },
    },
]


# ═══════════════════════════════════════════════════════════
# Tool implementations
# ═══════════════════════════════════════════════════════════

def _sanitize_name(name: str) -> str:
    """Sanitize skill name to safe kebab-case."""
    name = name.lower().strip()
    name = re.sub(r'[^a-z0-9\-]', '-', name)
    name = re.sub(r'-+', '-', name).strip('-')
    return name


def _find_skill_path(name: str) -> Path | None:
    """Find a skill by name — searches agent-created first, then all skills."""
    clean_name = _sanitize_name(name)
    
    # Check agent-created directory first
    agent_path = AGENT_SKILLS_DIR / clean_name / "SKILL.md"
    if agent_path.exists():
        return agent_path
    
    # Check all skills (for patching human-authored ones too)
    all_skills_dir = Path(__file__).parent.parent.parent / "_agent" / "skills"
    skill_path = all_skills_dir / clean_name / "SKILL.md"
    if skill_path.exists():
        return skill_path
    
    # Try with underscores
    alt_name = clean_name.replace("-", "_")
    skill_path = all_skills_dir / alt_name / "SKILL.md"
    if skill_path.exists():
        return skill_path
    
    return None


def create_skill(name: str, content: str, category: str = "", **kwargs) -> str:
    """Create a new skill SKILL.md file."""
    clean_name = _sanitize_name(name)
    
    if not clean_name:
        return "Error: Invalid skill name."
    
    if not content or len(content.strip()) < 20:
        return "Error: Skill content too short. Provide meaningful instructions."
    
    # Ensure content has frontmatter
    if not content.strip().startswith("---"):
        content = f"""---
name: {clean_name}
description: Auto-generated skill from successful task execution
category: {category or 'general'}
author: agent
---

{content}"""
    
    # Create skill directory
    skill_dir = AGENT_SKILLS_DIR / clean_name
    skill_dir.mkdir(parents=True, exist_ok=True)
    
    skill_path = skill_dir / "SKILL.md"
    if skill_path.exists():
        return f"Error: Skill '{clean_name}' already exists. Use patch_skill to update it."
    
    try:
        skill_path.write_text(content, encoding="utf-8")
        logger.info(f"Created new skill: {clean_name} at {skill_path}")
        return f"✅ Skill '{clean_name}' created at {skill_path}"
    except Exception as e:
        return f"Error creating skill: {e}"


def patch_skill(name: str, old_text: str, new_text: str, **kwargs) -> str:
    """Patch an existing skill by replacing text."""
    skill_path = _find_skill_path(name)
    
    if not skill_path:
        return f"Error: Skill '{name}' not found."
    
    try:
        current_content = skill_path.read_text(encoding="utf-8")
        
        if old_text not in current_content:
            return f"Error: Could not find the text to replace in skill '{name}'."
        
        # Count occurrences to warn about multiple matches
        count = current_content.count(old_text)
        updated_content = current_content.replace(old_text, new_text)
        
        skill_path.write_text(updated_content, encoding="utf-8")
        
        msg = f"✅ Skill '{name}' patched successfully."
        if count > 1:
            msg += f" (Note: {count} occurrences were replaced)"
        
        logger.info(f"Patched skill: {name}")
        return msg
    except Exception as e:
        return f"Error patching skill: {e}"


def delete_skill(name: str, **kwargs) -> str:
    """Delete an agent-created skill (safety: only from agent-created directory)."""
    clean_name = _sanitize_name(name)
    
    skill_dir = AGENT_SKILLS_DIR / clean_name
    if not skill_dir.exists():
        return f"Error: Agent-created skill '{clean_name}' not found. Can only delete skills from _agent/skills/agent-created/."
    
    try:
        import shutil
        shutil.rmtree(skill_dir)
        logger.info(f"Deleted agent-created skill: {clean_name}")
        return f"✅ Skill '{clean_name}' deleted."
    except Exception as e:
        return f"Error deleting skill: {e}"


# ── Tool dispatcher ───────────────────────────────────────

TOOL_HANDLERS = {
    "create_skill": create_skill,
    "patch_skill": patch_skill,
    "delete_skill": delete_skill,
}

__all__ = ["TOOL_SCHEMAS", "TOOL_HANDLERS"]
