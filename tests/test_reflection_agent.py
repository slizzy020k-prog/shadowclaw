import pytest
from unittest.mock import MagicMock, patch
from shadowclaw.core.reflection_agent import ReflectionAgent

@pytest.fixture
def mock_agent():
    agent = MagicMock()
    agent.sqlite = MagicMock()
    agent.qdrant = MagicMock()
    return agent

def test_reflection_agent_reflect_on_sessions(mock_agent):
    reflection = ReflectionAgent(mock_agent)
    
    # Mock data for reflection
    mock_agent.sqlite.get_all_sessions.return_value = [{"id": "s1", "last_active": "now"}]
    mock_agent.sqlite.get_session_messages.return_value = [{"role": "user", "content": "hello"}]
    
    # Mock LLM response for distillation
    mock_agent.process_raw.return_value = """
    - Rule 1: Always use stealth=True for scraper.
    - Rule 2: Use -sT for nmap.
    """
    
    reflection.reflect_on_sessions(limit_sessions=1)
    
    # Verify RAG store was called for each lesson
    assert mock_agent.rag.store.call_count == 2

def test_reflection_agent_get_tactical_context(mock_agent):
    reflection = ReflectionAgent(mock_agent)
    
    # Mock RAG retrieve result (matching the dictionary structure in get_tactical_context)
    mock_agent.rag.retrieve.return_value = [
        {"payload": {"text": "Use -sT for nmap"}}
    ]
    
    context = reflection.get_tactical_context("nmap scan")
    assert "Use -sT for nmap" in context
