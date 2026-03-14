"""Mission Reporting — generates tactical mission summaries and PDFs."""

import logging
import os
from datetime import datetime
from typing import Dict, Any

logger = logging.getLogger("shadowclaw.core.reporting")

class MissionReporter:
    """Generates human-readable reports from mission data."""

    def __init__(self, reports_dir: str = "workspace/reports"):
        self.reports_dir = reports_dir
        os.makedirs(self.reports_dir, exist_ok=True)

    def generate_markdown_report(self, mission_summary: Dict[str, Any]) -> str:
        """Create a markdown report for a mission."""
        mission_id = mission_summary.get("id", "unknown")
        objective = mission_summary.get("objective", "N/A")
        status = mission_summary.get("status", "N/A")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        report_lines = [
            f"# ShadowClaw Tactical Mission Report",
            f"**Mission ID:** `{mission_id}`",
            f"**Objective:** {objective}",
            f"**Status:** {status.upper()}",
            f"**Generated At:** {timestamp}",
            "",
            "## 📜 Mission Log Timeline",
        ]
        
        logs = mission_summary.get("logs", [])
        if not logs:
            report_lines.append("*No logs recorded.*")
        else:
            for log in logs:
                report_lines.append(f"- {log}")
        
        report_lines.append("\n---\n*Confidential - ShadowClaw Nexus Prime Output*")
        
        report_content = "\n".join(report_lines)
        report_path = os.path.join(self.reports_dir, f"mission_{mission_id}_report.md")
        
        with open(report_path, "w") as f:
            f.write(report_content)
        
        logger.info(f"Report generated for mission {mission_id}: {report_path}")
        return report_path

    # Placeholder for PDF generation
    def generate_pdf_report(self, mission_summary: Dict[str, Any]) -> str:
        """Stub for PDF generation."""
        return self.generate_markdown_report(mission_summary)
