import pytest
from unittest.mock import MagicMock, patch
from shadowclaw.core.autogen_worker import AutoGenSwarm

@pytest.fixture
def mock_config():
    config = MagicMock()
    config.ollama_general_model = "test-model"
    config.ollama_base_url = "http://localhost:11434"
    return config

def test_autogen_swarm_initialization(mock_config):
    # Just verify it can instantiate with the new imports
    swarm = AutoGenSwarm(mock_config)
    assert swarm.config == mock_config
    assert "test-model" in str(swarm.llm_config)

def test_autogen_swarm_run_task(mock_config):
    # AutoGenSwarm now delegates to SwarmController
    with patch("shadowclaw.core.autogen_worker.SwarmController") as mock_controller_cls:
        mock_controller = mock_controller_cls.return_value
        # Mock mission creation and execution
        mock_mission = MagicMock()
        mock_mission.id = "mission-123"
        mock_controller.create_mission.return_value = mock_mission
        mock_controller.run_mission.return_value = "Mission result"
        
        swarm = AutoGenSwarm(mock_config)
        result = swarm.run_task("Task A")
        
        assert result == "Mission result"
        mock_controller.create_mission.assert_called_once()
        mock_controller.run_mission.assert_called_once_with("mission-123")
