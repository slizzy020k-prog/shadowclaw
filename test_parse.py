import sys
sys.path.append('.')
from shadowclaw.tools.dataset_ingestor import ingest_dataset
from shadowclaw.memory.qdrant_store import QdrantStore
from shadowclaw.memory.rag import RAGPipeline

class DummyRAG:
    def store(self, text, collection, metadata):
        print(f"Stored chunk '{text[:20]}...' in {collection}")
        return True

print(ingest_dataset('/tmp/test_pentest_data.txt', 'pentest', rag_pipeline=DummyRAG()))
