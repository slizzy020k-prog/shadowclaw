import pytest
import os
from unittest.mock import MagicMock, patch
from shadowclaw.core.autogen_worker import AutoGenSwarm

@pytest.fixture
def mock_config():
    config = MagicMock()
    config.ollama_general_model = "test-model"
    config.ollama_base_url = "http://localhost:11434"
    return config

def test_autogen_swarm_initialization(mock_config):
    with patch("shadowclaw.core.autogen_worker.AssistantAgent"), \
         patch("shadowclaw.core.autogen_worker.UserProxyAgent"):
        swarm = AutoGenSwarm(mock_config)
        assert swarm.config == mock_config
        assert "test-model" in str(swarm.llm_config)

def test_autogen_swarm_run_task(mock_config):
    with patch("shadowclaw.core.autogen_worker.AssistantAgent"), \
         patch("shadowclaw.core.autogen_worker.UserProxyAgent") as mock_proxy_out, \
         patch("shadowclaw.core.autogen_worker.GroupChat"), \
         patch("shadowclaw.core.autogen_worker.GroupChatManager"):
        
        swarm = AutoGenSwarm(mock_config)
        
        # Mock the chat result
        mock_chat_result = MagicMock()
        mock_chat_result.summary = "Test summary"
        mock_proxy_out.return_value.initiate_chat.return_value = mock_chat_result
        
        result = swarm.run_task("Task 1")
        assert "Test summary" in result
        mock_proxy_out.return_value.initiate_chat.assert_called_once()
