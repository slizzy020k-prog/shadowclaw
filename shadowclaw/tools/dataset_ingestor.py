"""Dataset Ingestor — Reads files and embeds them into the agent's memory banks."""

import os
import json
import csv
import logging
from typing import Any

logger = logging.getLogger("shadowclaw.tools.ingest")

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "ingest_dataset",
            "description": "Ingest a local dataset file (.txt, .json, .csv) into the vector memory database so it can be recalled later.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Absolute path to the dataset file to ingest."
                    },
                    "category": {
                        "type": "string",
                        "enum": ["general", "pentest"],
                        "description": "Which memory bank to store this in. Use 'pentest' for hacking/exploit datasets, 'general' for everything else."
                    },
                    "chunk_size": {
                        "type": "integer",
                        "description": "Target character size for chunking (default: 1000)."
                    }
                },
                "required": ["file_path", "category"]
            }
        }
    }
]

def chunk_text(text: str, chunk_size: int = 1000) -> list[str]:
    """Basic chunking by characters, attempting to respect newlines."""
    chunks = []
    current_chunk = []
    current_length = 0
    
    for line in text.split('\n'):
        if current_length + len(line) > chunk_size and current_chunk:
            chunks.append('\n'.join(current_chunk))
            current_chunk = [line]
            current_length = len(line)
        else:
            current_chunk.append(line)
            current_length += len(line)
            
    if current_chunk:
        chunks.append('\n'.join(current_chunk))
        
    return chunks

def ingest_dataset(file_path: str, category: str, chunk_size: int = 1000, rag_pipeline: Any = None, **kwargs) -> str:
    """Ingest a dataset into Qdrant."""
    if not rag_pipeline:
        return "Error: RAG pipeline context not available. Cannot vectorise data."
        
    if not os.path.exists(file_path):
        return f"Error: File {file_path} does not exist."
        
    ext = os.path.splitext(file_path)[1].lower()
    collection_name = f"shadowclaw_{category}"
    
    logger.info(f"Ingesting {file_path} into {collection_name}...")
    
    try:
        chunks = []
        
        if ext == '.txt' or ext == '.md':
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                chunks = chunk_text(content, chunk_size)
                
        elif ext == '.json':
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    for item in data:
                        chunks.append(json.dumps(item, indent=2))
                else:
                    chunks = chunk_text(json.dumps(data, indent=2), chunk_size)
                    
        elif ext == '.csv':
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Convert each row to a readable string format
                    row_str = " | ".join(f"{k}: {v}" for k, v in row.items())
                    chunks.append(row_str)
        else:
            return f"Error: Unsupported file extension {ext}. Only .txt, .md, .csv, and .json are supported."
            
        if not chunks:
            return f"Warning: {file_path} was parsed but no valid content was found."
            
        # Store chunks in Qdrant
        successful = 0
        for i, chunk in enumerate(chunks):
            metadata = {
                "source": os.path.basename(file_path),
                "type": "dataset",
                "chunk_index": i
            }
            res = rag_pipeline.store(text=chunk, collection=collection_name, metadata=metadata)
            if res:
                successful += 1
                
        return f"✅ Successfully ingested {successful}/{len(chunks)} chunks from {file_path} into the '{category}' memory bank."
        
    except Exception as e:
        logger.error(f"Error ingesting {file_path}: {e}")
        return f"❌ Failed to ingest dataset: {e}"

TOOL_HANDLERS = {
    "ingest_dataset": ingest_dataset
}

__all__ = ["TOOL_SCHEMAS", "TOOL_HANDLERS"]
