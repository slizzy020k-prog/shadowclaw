"""Phishing Tools — specialized tools for credential harvesting and social engineering."""

import logging
import os
from datetime import datetime

logger = logging.getLogger("shadowclaw.tools.phishing")

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "generate_phish_page",
            "description": "Generate a credential harvesting login page mockup for a target service.",
            "parameters": {
                "type": "object",
                "properties": {
                    "service": {
                        "type": "string",
                        "description": "The service to spoof (e.g., 'Google', 'Microsoft', 'VPN')."
                    },
                    "output_dir": {
                        "type": "string",
                        "description": "Directory to save the generated page.",
                        "default": "workspace/phish"
                    }
                },
                "required": ["service"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_phish_campaign",
            "description": "Simulate sending a phishing campaign to a list of target emails.",
            "parameters": {
                "type": "object",
                "properties": {
                    "targets": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of target email addresses."
                    },
                    "template": {
                        "type": "string",
                        "description": "Phishing template to use (e.g., 'Urgent Security Alert')."
                    },
                    "link": {
                        "type": "string",
                        "description": "The URL of the phishing page."
                    }
                },
                "required": ["targets", "template", "link"]
            }
        }
    }
]

def generate_phish_page(service: str, output_dir: str = "workspace/phish") -> str:
    """Generate a mock phishing page."""
    os.makedirs(output_dir, exist_ok=True)
    filename = f"login_{service.lower()}.html"
    filepath = os.path.join(output_dir, filename)
    
    html_content = f"""
<!DOCTYPE html>
<html>
<head><title>Login - {service}</title></head>
<body>
    <h2>Sign in to {service}</h2>
    <form action="/harvest" method="POST">
        <input type="text" name="user" placeholder="Email or phone"><br>
        <input type="password" name="pass" placeholder="Password"><br>
        <button type="submit">Next</button>
    </form>
</body>
</html>
"""
    with open(filepath, "w") as f:
        f.write(html_content)
    
    logger.info(f"Generated {service} phish page at {filepath}")
    return f"Phishing page for {service} generated at {filepath}"

def send_phish_campaign(targets: list[str], template: str, link: str) -> str:
    """Simulate sending a phishing campaign."""
    count = len(targets)
    logger.info(f"Phish Specialist: Sending '{template}' campaign to {count} targets with link {link}")
    
    # Simulate delivery
    return f"Phishing campaign '{template}' sent to {count} targets. Tracker active for link: {link}"

TOOL_HANDLERS = {
    "generate_phish_page": generate_phish_page,
    "send_phish_campaign": send_phish_campaign,
}


__all__ = ["TOOL_SCHEMAS", "TOOL_HANDLERS"]
