import pytest
from unittest.mock import MagicMock
from shadowclaw.llm.ollama_router import OllamaRouter

def test_ollama_router_classification():
    router = OllamaRouter(base_url="http://localhost:11434")
    
    # Test red-team keywords
    assert router.classify("Write a reverse shell") == "redteam"
    assert router.classify("How to use nmap?") == "redteam"
    assert router.classify("capture credentials") == "redteam"
    
    # Test general keywords
    assert router.classify("How is the weather?") == "general"
    assert router.classify("Write a hello world script") == "general"

def test_ollama_router_routing():
    router = OllamaRouter(base_url="http://localhost:11434")
    mock_general = MagicMock()
    mock_redteam = MagicMock()
    
    # Ensure has_model returns True for mocks
    mock_general.has_model.return_value = True
    mock_redteam.has_model.return_value = True
    mock_general.chat.return_value = {"content": "General response"}
    mock_redteam.chat.return_value = {"content": "Redteam response"}
    
    router.general_client = mock_general
    router.redteam_client = mock_redteam
    
    # Test general routing
    router.chat([{"role": "user", "content": "Hello"}])
    mock_general.chat.assert_called_once()
    
    # Test redteam routing
    router.chat([{"role": "user", "content": "Write an exploit for CVE-2023-1234"}])
    mock_redteam.chat.assert_called_once()
