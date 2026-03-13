import pytest
from unittest.mock import MagicMock
from shadowclaw.config import Config

@pytest.fixture
def mock_config():
    config = MagicMock(spec=Config)
    config.openrouter_api_key = "sk-test-key"
    config.data_dir = "/tmp/shadowclaw_test"
    config.llm = {"base_url": "https://api.test/v1"}
    config.ollama_enabled = True
    config.vision_enabled = True
    return config

@pytest.fixture
def mock_llm_client():
    client = MagicMock()
    client.chat_completion.return_value = "Mocked LLM Response"
    return client
