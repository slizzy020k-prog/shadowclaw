"""Docling Document Ingestion Tool — converts PDF/DOCX to Markdown for RAG."""

import logging
from pathlib import Path
from typing import Any

from docling.document_converter import DocumentConverter
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

logger = logging.getLogger("shadowclaw.tools")

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "ingest_document",
            "description": "Converts a PDF or DOCX file to Markdown and stores it in the RAG memory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to the PDF or DOCX file to ingest."
                    },
                    "collection": {
                        "type": "string",
                        "description": "RAG collection name (default: shadowclaw_general)",
                        "default": "shadowclaw_general"
                    }
                },
                "required": ["file_path"]
            }
        }
    }
]

def ingest_document(file_path: str, collection: str = "shadowclaw_general", **kwargs) -> str:
    """Ingests a document into the RAG memory using Docling."""
    path = Path(file_path)
    if not path.exists():
        return f"❌ File not found: {file_path}"
    
    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            transient=True,
        ) as progress:
            # Phase 1: Conversion
            conv_task = progress.add_task("[cyan]Converting document...", total=100)
            converter = DocumentConverter()
            result = converter.convert(str(path))
            markdown_content = result.document.export_to_markdown()
            progress.update(conv_task, completed=100)
            
            # Phase 2: RAG Storage
            rag = kwargs.get("rag_pipeline")
            if not rag:
                 return "❌ RAG pipeline not found in tool context."
            
            store_task = progress.add_task("[magenta]Storing in RAG memory...", total=100)
            
            metadata = {
                "source": str(path),
                "type": "document_ingestion",
                "filename": path.name
            }
            
            # We use RAG's upsert_document but wrap it for progress if we can,
            # or just call it and update to 100 since it's usually fast enough for single docs.
            # RAGPipeline.upsert_document handles chunking internally.
            if hasattr(rag, "upsert_document"):
                 rag.upsert_document(text=markdown_content, metadata=metadata, collection_name=collection)
            else:
                 rag.qdrant.upsert(texts=[markdown_content], metadatas=[metadata], collection_name=collection)
            
            progress.update(store_task, completed=100)
            
        return f"✅ Successfully ingested '{path.name}' into {collection}.\nPreview (first 500 chars):\n{markdown_content[:500]}..."
        
    except Exception as e:
        logger.error(f"Docling ingestion failed: {e}")
        return f"❌ Docling ingestion failed: {str(e)}"

TOOL_HANDLERS = {
    "ingest_document": ingest_document
}
