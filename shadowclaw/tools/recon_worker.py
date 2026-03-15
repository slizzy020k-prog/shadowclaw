"""Recon Worker — Executes scans within the shadowclaw-recon-node container and publishes to Kafka."""

import json
import logging
import subprocess
from typing import Any

logger = logging.getLogger("shadowclaw.tools.recon")

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "run_masscan",
            "description": "Run masscan (high-speed port scanner) against a target scope via the recon node and pipe results to Kafka/ELK.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {"type": "string", "description": "Target IP, range, or CIDR (e.g., '10.0.0.0/8')."},
                    "ports": {"type": "string", "description": "Ports to scan (e.g., '80,443' or '1-1000')."},
                    "rate": {"type": "integer", "description": "Packets per second rate (default 1000)."}
                },
                "required": ["target", "ports"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_zmap",
            "description": "Run zmap (single-port, internet-wide scanner) against a target scope via the recon node and pipe results to Kafka/ELK.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {"type": "string", "description": "Target network/CIDR (e.g., '192.168.1.0/24')."},
                    "port": {"type": "integer", "description": "The single port to scan (e.g., 80)."},
                    "rate": {"type": "integer", "description": "Packets per second rate (default 1000)."}
                },
                "required": ["target", "port"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_whatweb",
            "description": "Run WhatWeb (Next generation web scanner) to identify technologies via the recon node and pipe to Kafka/ELK.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {"type": "string", "description": "Target URL or IP (e.g., 'https://example.com')."}
                },
                "required": ["target"]
            }
        }
    }
]

def _publish_to_kafka(topic: str, data: dict):
    """Helper to publish data to Kafka from the host using docker exec, or simply print via docker exec."""
    # To keep it robust without requiring the host to have kafka libraries, 
    # we emit JSON into a simple python script running inside the recon-node container
    payload = json.dumps(data).replace("'", "''") # escape for bash
    
    script = f'''
import json
from kafka import KafkaProducer

try:
    producer = KafkaProducer(bootstrap_servers=["kafka:29092"], value_serializer=lambda v: json.dumps(v).encode("utf-8"))
    producer.send("{topic}", {payload})
    producer.flush()
except Exception as e:
    print(f"Failed to publish to Kafka: {{e}}")
'''
    try:
        subprocess.run(
            ["docker", "exec", "-i", "shadowclaw-recon-node", "python3", "-c", script],
            check=True,
            capture_output=True
        )
    except subprocess.CalledProcessError as e:
        logger.error(f"Kafka publish error: {e.stderr.decode()}")


def run_masscan(target: str, ports: str, rate: int = 1000, **kwargs) -> str:
    """Run masscan inside the container."""
    cmd = ["docker", "exec", "shadowclaw-recon-node", "masscan", target, "-p", ports, "--rate", str(rate), "-oJ", "-"]
    try:
        logger.info(f"Running masscan against {target}:{ports} at {rate} pps...")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        # Masscan JSON output looks like [ \n { record }, \n { record } \n ]
        # We'll forward it directly.
        if "error" in result.stderr.lower() and not result.stdout.strip():
             return f"Masscan Error: {result.stderr}"

        output = result.stdout.strip()
        if output:
            try:
                records = json.loads(output)
                for record in records:
                    record["tool"] = "masscan"
                    _publish_to_kafka("recon-results", record)
                return f"Masscan completed. Generated {len(records)} results and sent to Kafka/ELK.\nPreview: {output[:500]}..."
            except json.JSONDecodeError:
                return f"Masscan completed but output wasn't valid JSON. Output:\n{output[:500]}"
        return f"Masscan completed (no output generated). Stderr: {result.stderr[:200]}"
    except subprocess.TimeoutExpired:
        return f"Error: Masscan on {target} timed out after 5 minutes."
    except Exception as e:
        return f"Error running masscan: {e}"


def run_zmap(target: str, port: int, rate: int = 1000, **kwargs) -> str:
    """Run zmap inside the container."""
    # Zmap outputs one IP per line by default.
    cmd = ["docker", "exec", "shadowclaw-recon-node", "zmap", "-p", str(port), target, "-r", str(rate)]
    try:
         logger.info(f"Running zmap against {target} on port {port}...")
         result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
         
         if result.returncode != 0:
             return f"Zmap Error: {result.stderr}"
             
         ips = result.stdout.strip().split("\n")
         ips = [ip for ip in ips if ip.strip()]
         
         if ips:
             payload = {
                 "tool": "zmap",
                 "target": target,
                 "port": port,
                 "discovered_ips": ips
             }
             _publish_to_kafka("recon-results", payload)
             return f"Zmap completed. Found {len(ips)} IPs with port {port} open. Sent to Kafka/ELK."
             
         return f"Zmap completed. No open instances of port {port} found on {target}."
    except subprocess.TimeoutExpired:
        return f"Error: Zmap on {target} timed out after 5 minutes."
    except Exception as e:
         return f"Error running zmap: {e}"

def run_whatweb(target: str, **kwargs) -> str:
    """Run whatweb inside the container."""
    cmd = ["docker", "exec", "shadowclaw-recon-node", "whatweb", "--log-json", "-", target]
    try:
        logger.info(f"Running whatweb against {target}...")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        
        if result.returncode != 0 and not result.stdout.strip():
            return f"WhatWeb Error: {result.stderr}"
            
        output = result.stdout.strip()
        if output:
            try:
                records = json.loads(output)
                for record in records:
                    record["tool"] = "whatweb"
                    _publish_to_kafka("recon-results", record)
                return f"WhatWeb completed for {target}. Results sent to Kafka/ELK.\nPlugins detected: {output[:500]}..."
            except json.JSONDecodeError:
                return f"WhatWeb completed but could not parse JSON. Output:\n{output[:500]}"
                
        return "WhatWeb completed but produced no output."
    except subprocess.TimeoutExpired:
        return f"Error: Whatweb on {target} timed out after 2 minutes."
    except Exception as e:
        return f"Error running whatweb: {e}"


TOOL_HANDLERS = {
    "run_masscan": run_masscan,
    "run_zmap": run_zmap,
    "run_whatweb": run_whatweb,
}

__all__ = ["TOOL_SCHEMAS", "TOOL_HANDLERS"]
