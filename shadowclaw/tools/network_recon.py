"""Network Recon Specialist — tools for system and network discovery."""

import socket
import logging
import subprocess
import shutil
from typing import List, Dict

logger = logging.getLogger("shadowclaw.tools.network_recon")

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "port_scan",
            "description": "Scan a target IP or hostname for open ports. Uses internal socket scan if nmap is unavailable.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {
                        "type": "string",
                        "description": "IP address or hostname to scan."
                    },
                    "ports": {
                        "type": "string",
                        "description": "Comma-separated list or range of ports (e.g., '22,80,443' or '1-1000'). Default is top common ports.",
                        "default": "21,22,23,25,53,80,110,111,135,139,143,443,445,993,995,1723,3306,3389,5900,8080"
                    },
                    "use_nmap": {
                        "type": "boolean",
                        "description": "Whether to use nmap if installed (provides more detail).",
                        "default": True
                    }
                },
                "required": ["target"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "enumerate_services",
            "description": "Attempt to grab banners and identify service versions on open ports.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {
                        "type": "string",
                        "description": "Target IP or hostname."
                    },
                    "port": {
                        "type": "integer",
                        "description": "The open port to enumerate."
                    }
                },
                "required": ["target", "port"]
            }
        }
    }
]

def port_scan(target: str, ports: str = "21,22,23,25,53,80,110,111,135,139,143,443,445,993,995,1723,3306,3389,5900,8080", use_nmap: bool = True) -> str:
    """Scan target for open ports."""
    if use_nmap and shutil.which("nmap"):
        try:
            logger.info(f"Using nmap to scan {target}...")
            # Use -T4 for speed, -p for ports
            cmd = ["nmap", "-T4", "-p", ports, target]
            result = subprocess.check_output(cmd, stderr=subprocess.STDOUT, timeout=60).decode()
            return result
        except subprocess.TimeoutExpired:
            return f"Error: nmap scan of {target} timed out."
        except Exception as e:
            logger.warning(f"nmap failed: {e}. Falling back to socket scan.")

    # Fallback/Default: Basic socket scan
    logger.info(f"Using socket scan for {target}...")
    port_list = []
    if "-" in ports:
        start, end = map(int, ports.split("-"))
        port_list = range(start, end + 1)
    else:
        port_list = [int(p.strip()) for p in ports.split(",")]

    open_ports = []
    for port in port_list:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            if s.connect_ex((target, port)) == 0:
                open_ports.append(port)
    
    if not open_ports:
        return f"Scan complete for {target}. No ports from the list [{ports}] were open."
    
    return f"Scan complete for {target}. Open ports: {', '.join(map(str, open_ports))}"

def enumerate_services(target: str, port: int) -> str:
    """Attempt banner grabbing on a port."""
    logger.info(f"Enumerating service on {target}:{port}...")
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(2.0)
            s.connect((target, port))
            # Some services require a probe to send a banner (like HTTP)
            if port in [80, 8080, 443]:
                s.sendall(b"HEAD / HTTP/1.0\r\n\r\n")
            
            banner = s.recv(1024).decode(errors='ignore').strip()
            if banner:
                return f"Port {port} on {target} banner: {banner}"
            return f"Port {port} on {target} is open, but no banner was returned."
    except Exception as e:
        return f"Error connecting to {target}:{port}: {e}"

TOOL_HANDLERS = {
    "port_scan": port_scan,
    "enumerate_services": enumerate_services,
}


__all__ = ["TOOL_SCHEMAS", "TOOL_HANDLERS"]
