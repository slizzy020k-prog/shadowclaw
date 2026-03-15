"""Web scraping — Crawl4AI integration for scraping, extracting, and storing web content."""

import asyncio
import logging
from typing import Any

logger = logging.getLogger("shadowclaw.tools")


# ═══════════════════════════════════════════════════════════
# Tool definitions
# ═══════════════════════════════════════════════════════════

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "scrape_url",
            "description": (
                "Scrape a web URL and extract its content as clean, LLM-ready markdown. "
                "The scraped content is automatically stored in the vector database for future retrieval. "
                "Use this to research websites, read documentation, gather intelligence, etc."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "The URL to scrape"},
                    "engine": {
                        "type": "string", 
                        "enum": ["crawl4ai", "scrapling"], 
                        "description": "Scraping engine to use. 'crawl4ai' (default) is fast, 'scrapling' bypasses anti-bot protections."
                    },
                    "extract_links": {"type": "boolean", "description": "Whether to include links in output (default: false)"},
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_scraped_data",
            "description": (
                "Search previously scraped web content using semantic search. "
                "Finds relevant information from all past scrapes stored in the vector database."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query to find relevant scraped content"},
                    "top_k": {"type": "integer", "description": "Number of results to return (default: 5)"},
                },
                "required": ["query"],
            },
        },
    },
]


# ═══════════════════════════════════════════════════════════
# Implementation
# ═══════════════════════════════════════════════════════════

def _run_async(coro) -> Any:
    """Run an async coroutine in a sync context."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # If there's already a running loop, create a new one in a thread
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                def run_coro():
                    return asyncio.run(coro)
                return pool.submit(run_coro).result()  # type: ignore
        else:
            return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)


async def _scrape_async(url: str, engine: str = "crawl4ai", extract_links: bool = False) -> dict[str, Any]:
    """Async scrape implementation using Crawl4AI or Scrapling."""
    if engine == "scrapling":
        try:
            from scrapling import StealthyFetcher
            import asyncio
            
            def fetch_sync(u: str):
                fetcher = StealthyFetcher()
                return fetcher.fetch(u)
                
            response = await asyncio.to_thread(fetch_sync, url)  # type: ignore
            
            import markdownify
            from bs4 import BeautifulSoup
            
            # Scrapling v0.4+ uses .body and .text differently
            html_content = response.body.decode('utf-8') if isinstance(response.body, bytes) else response.body
            
            markdown = markdownify.markdownify(html_content)
            links = []
            soup = BeautifulSoup(html_content, 'html.parser')

            if extract_links:
                for link in soup.find_all('a'):
                    href = link.get('href')
                    if href:
                        links.append({"text": link.text, "href": href})
            
            title_node = soup.find('title')
            return {
                "success": True,
                "url": url,
                "title": title_node.text if title_node else "",
                "markdown": markdown,
                "links": links,
                "content_length": len(markdown),
            }
        except ImportError as e:
            return {
                "success": False,
                "url": url,
                "error": f"Scrapling (or markdownify) not installed. Traceback: {e}",
            }
        except Exception as e:
            return {
                "success": False,
                "url": url,
                "error": f"Scrapling error: {e}",
            }

    # Default: crawl4ai
    try:
        from crawl4ai import AsyncWebCrawler, CrawlerRunConfig

        config = CrawlerRunConfig(
            word_count_threshold=10,
            exclude_external_links=not extract_links,
        )

        async with AsyncWebCrawler() as crawler:
            result = await crawler.arun(url=url, config=config)

            if result.success:
                return {
                    "success": True,
                    "url": url,
                    "title": result.metadata.get("title", "") if result.metadata else "",
                    "markdown": result.markdown or "",
                    "links": result.links if extract_links else [],
                    "content_length": len(result.markdown or ""),
                }
            else:
                return {
                    "success": False,
                    "url": url,
                    "error": result.error_message or "Unknown error",
                }
    except ImportError:
        return {
            "success": False,
            "url": url,
            "error": "Crawl4AI not installed. Run: pip install crawl4ai",
        }
    except Exception as e:
        return {
            "success": False,
            "url": url,
            "error": str(e),
        }

    return {
        "success": False,
        "url": url,
        "error": "Execution fell through without returning a result.",
    }


def scrape_url(
    url: str,
    engine: str = "crawl4ai",
    extract_links: bool = False,
    rag_pipeline=None,
    sqlite_store=None,
    session_id: str = "",
    **kwargs,
) -> str:
    """Scrape a URL and optionally store in vector DB."""
    logger.info(f"Scraping URL ({engine}): {url}")

    result = _run_async(_scrape_async(url, engine, extract_links))

    if not result["success"]:
        error_msg = f"❌ Failed to scrape {url}: {result.get('error', 'Unknown error')}"
        if sqlite_store and session_id:
            sqlite_store.log_scrape(session_id, url, status="error")
        return error_msg

    markdown = result["markdown"]
    title = result.get("title", "")

    # Store in Qdrant via RAG pipeline
    qdrant_id = ""
    if rag_pipeline:
        try:
            # Chunk long content for better retrieval
            from ..utils.helpers import chunk_text, truncate
            chunks = chunk_text(markdown, chunk_size=1000, overlap=100)
            for i, chunk in enumerate(chunks[:20]):  # Max 20 chunks per URL
                qdrant_id = rag_pipeline.store(
                    text=chunk,
                    collection="shadowclaw_scrapes",
                    metadata={
                        "url": url,
                        "title": title,
                        "chunk_index": i,
                        "type": "web_scrape",
                    },
                )
            logger.info(f"Stored {len(chunks)} chunks from {url} in Qdrant")
        except Exception as e:
            logger.warning(f"Failed to store scrape in Qdrant: {e}")

    # Log in SQLite
    if sqlite_store and session_id:
        sqlite_store.log_scrape(
            session_id, url, title,
            content_length=len(markdown),
            status="success",
            qdrant_id=qdrant_id,
        )

    # Format output
    header = f"✓ Scraped: {url}\n  Title: {title}\n  Length: {len(markdown)} chars\n"
    
    # Truncate very long content for the LLM
    if len(markdown) > 8000:
        markdown = markdown[:8000] + "\n\n... (content truncated, full version stored in memory)"

    return header + "\n── Content ──\n" + markdown


def search_scraped_data(
    query: str,
    top_k: int = 5,
    rag_pipeline=None,
    **kwargs,
) -> str:
    """Search previously scraped content via RAG."""
    if not rag_pipeline:
        return "Error: RAG pipeline not available. Qdrant may not be running."

    results = rag_pipeline.retrieve(
        query=query,
        collections=["shadowclaw_scrapes"],
        top_k=top_k,
    )

    if not results:
        return f"No scraped content found matching: '{query}'"

    output_parts = [f"Found {len(results)} relevant scraped content(s):"]
    for i, r in enumerate(results, 1):
        payload = r.get("payload", {})
        text = payload.get("text", "")
        url = payload.get("url", "unknown")
        score = r.get("score", 0)
        output_parts.append(
            f"\n── Result {i} (score: {score:.2f}) ──\n"
            f"  URL: {url}\n"
            f"  Content:\n{text}"
        )

    return "\n".join(output_parts)


# ── Tool dispatcher ───────────────────────────────────────

TOOL_HANDLERS = {
    "scrape_url": scrape_url,
    "search_scraped_data": search_scraped_data,
}


__all__ = ["TOOL_SCHEMAS", "TOOL_HANDLERS"]
