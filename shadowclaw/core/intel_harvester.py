import logging
import time
import requests
import xml.etree.ElementTree as ET
from typing import Any, List

logger = logging.getLogger("shadowclaw.core")

class IntelHarvester:
    """Periodically fetches and indexes security intelligence from real RSS feeds."""

    FEEDS = [
        "https://nvd.nist.gov/feeds/xml/cve/misc/nvd-rss.xml",
        "https://www.cisa.gov/cybersecurity-advisories/all.xml"
    ]

    def __init__(self, agent: Any):
        self.agent = agent
        self.active = False

    def start(self):
        self.active = True
        logger.info("Intel Harvester service started.")

    def fetch_intelligence(self) -> List[Dict[str, str]]:
        """Fetch real intelligence from configured feeds."""
        results = []
        for url in self.FEEDS:
            try:
                resp = requests.get(url, timeout=10)
                if resp.status_code == 200:
                    root = ET.fromstring(resp.content)
                    # Simple RSS/Atom parser
                    for item in root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry"):
                        title = item.find("title") or item.find("{http://www.w3.org/2005/Atom}title")
                        link = item.find("link") or item.find("{http://www.w3.org/2005/Atom}link")
                        desc = item.find("description") or item.find("{http://www.w3.org/2005/Atom}summary")
                        
                        results.append({
                            "title": title.text if title is not None else "No Title",
                            "content": desc.text if desc is not None else "",
                            "source": url
                        })
            except Exception as e:
                logger.warning(f"Failed to fetch feed {url}: {e}")
        return results

    def index_intel(self):
        """Fetch and index into RAG memory."""
        items = self.fetch_intelligence()
        for item in items:
            combined_text = f"TITLE: {item['title']}\nCONTENT: {item['content']}"
            self.agent.rag.store(
                text=combined_text,
                collection="shadowclaw_intel",
                metadata={"type": "intelligence", "source": item['source']}
            )
        logger.info(f"Indexed {len(items)} new intelligence items.")
        return len(items)
