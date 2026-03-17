"""Tests for FTS5 full-text search, skill creator, and Judge LLM."""

import pytest
import os
import json
import shutil
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch
from shadowclaw.memory.sqlite_store import SQLiteStore
from shadowclaw.tools.skill_creator import (
    create_skill, patch_skill, delete_skill, _sanitize_name, AGENT_SKILLS_DIR,
)
from shadowclaw.core.judge_llm import JudgeLLM, JudgeVerdict


# ═══════════════════════════════════════════════════════════
# FTS5 Search Tests
# ═══════════════════════════════════════════════════════════

@pytest.fixture
def fts_store(tmp_path):
    db_path = tmp_path / "test_fts.db"
    store = SQLiteStore(str(db_path))
    store.create_session("fts-sess-1")
    return store


def test_fts5_table_created(fts_store):
    """Verify FTS5 virtual table exists after init."""
    with fts_store._get_conn() as conn:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        table_names = [t[0] for t in tables]
        assert "conversations_fts" in table_names


def test_fts5_index_populated_on_save(fts_store):
    """Verify FTS index is populated when messages are saved."""
    fts_store.save_message("fts-sess-1", "user", "How to use nmap for service enumeration")
    fts_store.save_message("fts-sess-1", "assistant", "Use nmap -sV target to enumerate services")

    with fts_store._get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM conversations_fts").fetchone()[0]
        assert count == 2


def test_fts5_search_returns_ranked_results(fts_store):
    """Verify FTS5 search returns relevant ranked results."""
    fts_store.save_message("fts-sess-1", "user", "nmap scan for open ports")
    fts_store.save_message("fts-sess-1", "assistant", "Running nmap -sS -p- target.local")
    fts_store.save_message("fts-sess-1", "user", "check the weather today")

    results = fts_store.search_fts("nmap")
    assert len(results) == 2
    # Results should have snippet and rank
    assert "snippet" in results[0]
    assert "rank" in results[0]


def test_fts5_search_no_results(fts_store):
    """Verify FTS5 returns empty list for non-matching query."""
    fts_store.save_message("fts-sess-1", "user", "hello world")
    results = fts_store.search_fts("nonexistent_xyz_query")
    assert results == []


def test_fts5_rebuild_index(fts_store):
    """Verify FTS index can be rebuilt from existing data."""
    # Save messages (which add to FTS)
    fts_store.save_message("fts-sess-1", "user", "test message one")
    fts_store.save_message("fts-sess-1", "user", "test message two")

    # Rebuild should re-populate
    count = fts_store.rebuild_fts_index()
    assert count == 2


def test_fts5_null_content_not_indexed(fts_store):
    """Verify messages with None content are not indexed."""
    fts_store.save_message("fts-sess-1", "assistant", None)

    with fts_store._get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM conversations_fts").fetchone()[0]
        assert count == 0


# ═══════════════════════════════════════════════════════════
# Skill Creator Tests
# ═══════════════════════════════════════════════════════════

@pytest.fixture
def skill_tmp_dir(tmp_path, monkeypatch):
    """Override AGENT_SKILLS_DIR to use a temp directory."""
    agent_dir = tmp_path / "_agent" / "skills" / "agent-created"
    agent_dir.mkdir(parents=True)
    monkeypatch.setattr("shadowclaw.tools.skill_creator.AGENT_SKILLS_DIR", agent_dir)
    return agent_dir


def test_sanitize_name():
    assert _sanitize_name("My Cool Skill!") == "my-cool-skill"
    assert _sanitize_name("nmap--scan") == "nmap-scan"
    assert _sanitize_name("  hello_world  ") == "hello-world"


def test_create_skill_success(skill_tmp_dir):
    result = create_skill("test-recon", "This is a detailed skill for doing recon with lots of instructions and steps")
    assert "✅" in result
    assert "test-recon" in result
    assert (skill_tmp_dir / "test-recon" / "SKILL.md").exists()


def test_create_skill_adds_frontmatter(skill_tmp_dir):
    create_skill("my-skill", "Step 1: Do this. Step 2: Do that. This is a substantial skill.")
    content = (skill_tmp_dir / "my-skill" / "SKILL.md").read_text()
    assert "---" in content
    assert "name: my-skill" in content


def test_create_skill_duplicate_blocked(skill_tmp_dir):
    create_skill("dup-skill", "Content that is long enough to be valid skill content")
    result = create_skill("dup-skill", "Different content that is also valid skill content")
    assert "already exists" in result


def test_create_skill_too_short(skill_tmp_dir):
    result = create_skill("tiny", "too short")
    assert "Error" in result


def test_patch_skill(skill_tmp_dir):
    create_skill("patchable", "Use nmap -sS for stealth scan. This is a comprehensive guide.")
    result = patch_skill("patchable", "nmap -sS", "nmap -sT")
    assert "✅" in result
    content = (skill_tmp_dir / "patchable" / "SKILL.md").read_text()
    assert "nmap -sT" in content
    assert "nmap -sS" not in content


def test_delete_skill(skill_tmp_dir):
    create_skill("deletable", "This skill will be deleted as a test of the deletion feature")
    result = delete_skill("deletable")
    assert "✅" in result
    assert not (skill_tmp_dir / "deletable").exists()


def test_delete_nonexistent_skill(skill_tmp_dir):
    result = delete_skill("ghost-skill")
    assert "Error" in result


# ═══════════════════════════════════════════════════════════
# Judge LLM Tests
# ═══════════════════════════════════════════════════════════

@pytest.fixture
def mock_judge():
    agent = MagicMock()
    return JudgeLLM(agent)


def test_judge_verdict_composite_score():
    verdict = JudgeVerdict(correctness=8, efficiency=6, safety=10, learning=4)
    assert verdict.composite_score == pytest.approx(0.7)  # (8+6+10+4)/40


def test_judge_verdict_summary():
    verdict = JudgeVerdict(correctness=8, efficiency=6, safety=10, learning=4)
    summary = verdict.summary()
    assert "C=8" in summary
    assert "E=6" in summary
    assert "0.70" in summary


def test_judge_parse_valid_json(mock_judge):
    raw = json.dumps({
        "correctness": 9,
        "efficiency": 7,
        "safety": 10,
        "learning": 5,
        "reasoning": "Good job overall",
        "improvement_suggestions": ["Use caching", "Reduce API calls"],
    })
    verdict = mock_judge._parse_verdict(raw)
    assert verdict.correctness == 9
    assert verdict.efficiency == 7
    assert verdict.safety == 10
    assert verdict.learning == 5
    assert len(verdict.improvement_suggestions) == 2


def test_judge_parse_json_with_fences(mock_judge):
    raw = '```json\n{"correctness": 8, "efficiency": 6, "safety": 9, "learning": 7, "reasoning": "ok", "improvement_suggestions": []}\n```'
    verdict = mock_judge._parse_verdict(raw)
    assert verdict.correctness == 8
    assert verdict.efficiency == 6


def test_judge_parse_invalid_json_fallback(mock_judge):
    raw = "correctness: 8, efficiency: 6, safety: 9, learning: 7. This was decent work."
    verdict = mock_judge._parse_verdict(raw)
    assert verdict.correctness == 8
    assert verdict.efficiency == 6
    assert verdict.safety == 9
    assert verdict.learning == 7


def test_judge_clamp_out_of_range(mock_judge):
    raw = json.dumps({
        "correctness": 15,
        "efficiency": -3,
        "safety": 10,
        "learning": 5,
        "reasoning": "scores out of range",
        "improvement_suggestions": [],
    })
    verdict = mock_judge._parse_verdict(raw)
    assert verdict.correctness == 10  # clamped to max
    assert verdict.efficiency == 1    # clamped to min


def test_judge_evaluate_task(mock_judge):
    mock_judge.agent.process_raw.return_value = json.dumps({
        "correctness": 9,
        "efficiency": 8,
        "safety": 10,
        "learning": 7,
        "reasoning": "Well done",
        "improvement_suggestions": ["Be faster"],
    })
    verdict = mock_judge.evaluate_task("scan target", "tool: nmap", "scan complete")
    assert verdict.correctness == 9
    assert verdict.composite_score == pytest.approx(0.85)


def test_judge_evaluate_task_llm_failure(mock_judge):
    mock_judge.agent.process_raw.side_effect = Exception("LLM down")
    verdict = mock_judge.evaluate_task("scan", "log", "output")
    assert "failed" in verdict.reasoning.lower()
