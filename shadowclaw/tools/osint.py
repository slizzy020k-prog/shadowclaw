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
            "name": "hackertarget_search",
            "description": "Search HackerTarget for information about an IP or host (open source mapping).",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query (e.g., 'example.com' or '8.8.8.8')."
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "crtsh_search",
            "description": "Search crt.sh (Certificate Transparency logs) to discover subdomains for a domain API keyless.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The target domain to search (e.g., 'example.com')."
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

def hackertarget_search(query: str, **kwargs) -> str:
    """Search HackerTarget for host information."""
    try:
        import requests
        logger.info(f"Searching HackerTarget for: {query}")
        url = f"https://api.hackertarget.com/hostsearch/?q={query}"
        
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        
        text = response.text.strip()
        if "error" in text.lower():
            return f"HackerTarget Error: {text}"
            
        return f"HackerTarget results for {query}:\n{text[:2000]}"
    except Exception as e:
        return f"Error searching HackerTarget: {e}"

def crtsh_search(query: str, **kwargs) -> str:
    """Search crt.sh to discover subdomains."""
    try:
        import requests
        logger.info(f"Searching crt.sh for: {query}")
        url = f"https://crt.sh/?q={query}&output=json"
        
        # crt.sh sometimes throws 502/503 under load, setting timeout
        response = requests.get(url, timeout=30)
        
        if response.status_code != 200:
             return f"Error: crt.sh returned status code {response.status_code}"
             
        data = response.json()
        subdomains = set()
        for entry in data:
            name_value = entry.get("name_value", "")
            # Handle multiple subdomains joined by newlines in single entries
            for sub in name_value.split("\n"):
                if sub:
                    subdomains.add(sub.strip().lower())
                    
        if not subdomains:
             return f"No subdomains found for {query} on crt.sh."
             
        results = "\n".join(sorted(list(subdomains)))
        return f"crt.sh Subdomains for {query}:\n{results[:2000]}" # Truncated if massive
    except Exception as e:
        return f"Error searching crt.sh: {e}"

TOOL_HANDLERS = {
    "metadata_analyzer": metadata_analyzer,
    "hackertarget_search": hackertarget_search,
    "crtsh_search": crtsh_search,
}


__all__ = ["TOOL_SCHEMAS", "TOOL_HANDLERS"]
