import pytest
from unittest.mock import MagicMock, patch
from shadowclaw.memory.qdrant_store import QdrantStore

@pytest.fixture
def mock_qdrant_client():
    with patch("shadowclaw.memory.qdrant_store.QdrantClient") as mock:
        yield mock.return_value

def test_qdrant_store_collection_handling(mock_qdrant_client):
    # Mock collection existence
    mock_qdrant_client.get_collections.return_value = MagicMock(collections=[])
    
    store = QdrantStore(host="localhost", port=6333)
    
    # Test ensure_collection (no vector_size arg in implementation)
    store.ensure_collection("test_col")
    mock_qdrant_client.create_collection.assert_called_once()

def test_qdrant_store_search(mock_qdrant_client):
    store = QdrantStore()
    
    # Mock query_points result structure
    mock_result = MagicMock()
    mock_point = MagicMock(id=1, payload={"text": "result 1"}, score=0.9)
    mock_result.points = [mock_point]
    mock_qdrant_client.query_points.return_value = mock_result
    
    results = store.search("test_col", query_vector=[0.1]*384)
    assert len(results) == 1
    assert results[0]["payload"]["text"] == "result 1"
