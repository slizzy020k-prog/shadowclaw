"""OSINT Harvester — tools for external intelligence gathering and metadata analysis."""

import logging
import os
import subprocess
import shutil
from typing import Dict, Any, Optional

logger = logging.getLogger("shadowclaw.tools.osint")

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "metadata_analyzer",
            "description": "Analyze a file for metadata (EXIF, author, software, etc.). Uses exiftool if available.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to the file to analyze."
                    }
                },
                "required": ["file_path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "shodan_search",
            "description": "Search Shodan for information about an IP or host. Requires SHODAN_API_KEY in environment or config.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The Shodan search query (e.g., 'ip:8.8.8.8' or 'apache')."
                    }
                },
                "required": ["query"]
            }
        }
    }
]

def metadata_analyzer(file_path: str) -> str:
    """Analyze file metadata."""
    if not os.path.exists(file_path):
        return f"Error: File {file_path} not found."

    if shutil.which("exiftool"):
        try:
            logger.info(f"Using exiftool to analyze {file_path}...")
            result = subprocess.check_output(["exiftool", file_path]).decode()
            return f"Metadata for {file_path}:\n{result}"
        except Exception as e:
            logger.warning(f"Exiftool failed: {e}. Falling back to basic file info.")

    # Fallback: Basic file info
    stat = os.stat(file_path)
    return (f"Basic info for {file_path}:\n"
            f"  Size: {stat.st_size} bytes\n"
            f"  Created: {stat.st_ctime}\n"
            f"  Modified: {stat.st_mtime}\n"
            f"  (Install exiftool for detailed metadata analysis)")

def shodan_search(query: str, config: Any = None, **kwargs) -> str:
    """Search Shodan."""
    api_key = os.environ.get("SHODAN_API_KEY")
    if not api_key and config:
        api_key = getattr(config, "shodan_api_key", None)

    if not api_key:
        return "Error: Shodan API key not found in environment or config."

    try:
        import requests
        logger.info(f"Searching Shodan for: {query}")
        # Very basic Shodan host search if query is an IP
        if query.replace('.', '').isdigit():
            url = f"https://api.shodan.io/shodan/host/{query}?key={api_key}"
        else:
            url = f"https://api.shodan.io/shodan/host/search?key={api_key}&query={query}"
        
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return f"Shodan results for {query}:\n{response.text[:2000]}..." # Truncated
    except Exception as e:
        return f"Error searching Shodan: {e}"

TOOL_HANDLERS = {
    "metadata_analyzer": metadata_analyzer,
    "shodan_search": shodan_search,
}
