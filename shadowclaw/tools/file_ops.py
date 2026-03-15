"""File system operations — read, write, edit, search, list files."""

import glob
import logging
import os
import re
import subprocess
from pathlib import Path
from typing import Any

logger = logging.getLogger("shadowclaw.tools")


# ═══════════════════════════════════════════════════════════
# Tool definitions (OpenAI function-calling schemas)
# ═══════════════════════════════════════════════════════════

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a file. Optionally specify start_line and end_line to read a range.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Absolute or relative path to the file"},
                    "start_line": {"type": "integer", "description": "Starting line number (1-indexed, optional)"},
                    "end_line": {"type": "integer", "description": "Ending line number (inclusive, optional)"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Create or overwrite a file with the given content. Parent directories are created automatically.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file to create/overwrite"},
                    "content": {"type": "string", "description": "Content to write to the file"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Replace specific text in a file. The old_text must match exactly.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file to edit"},
                    "old_text": {"type": "string", "description": "Exact text to find and replace"},
                    "new_text": {"type": "string", "description": "Replacement text"},
                },
                "required": ["path", "old_text", "new_text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": "List files and directories in the given path.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Directory path to list"},
                    "recursive": {"type": "boolean", "description": "Whether to list recursively (default: false)"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "Search for a pattern in files using grep. Returns matching lines with file paths and line numbers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Text pattern or regex to search for"},
                    "path": {"type": "string", "description": "Directory or file to search in"},
                    "file_pattern": {"type": "string", "description": "Glob pattern to filter files (e.g., '*.py')"},
                    "case_insensitive": {"type": "boolean", "description": "Case-insensitive search (default: true)"},
                },
                "required": ["pattern", "path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_files",
            "description": "Find files by name pattern. Returns list of matching file paths.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Glob pattern (e.g., '*.py', 'test_*')"},
                    "path": {"type": "string", "description": "Directory to search in"},
                },
                "required": ["pattern", "path"],
            },
        },
    },
]


# ═══════════════════════════════════════════════════════════
# Tool implementations
# ═══════════════════════════════════════════════════════════

def read_file(path: str, start_line: int | None = None, end_line: int | None = None, **kwargs) -> str:
    """Read file contents, optionally a line range."""
    p = Path(path).expanduser().resolve()
    if not p.exists():
        return f"Error: File not found: {p}"
    if not p.is_file():
        return f"Error: Not a file: {p}"
    
    try:
        content = p.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return f"Error reading {p}: {e}"

    if start_line or end_line:
        lines = content.splitlines(keepends=True)
        s = (start_line or 1) - 1
        e = end_line or len(lines)
        selected = lines[s:e]
        header = f"── {p} (lines {s+1}-{min(e, len(lines))} of {len(lines)}) ──\n"
        # Add line numbers
        numbered = [f"{s+i+1:4d} │ {line}" for i, line in enumerate(selected)]
        return header + "".join(numbered)
    else:
        lines = content.splitlines(keepends=True)
        header = f"── {p} ({len(lines)} lines) ──\n"
        if len(lines) > 500:
            # Truncate very large files
            numbered = [f"{i+1:4d} │ {line}" for i, line in enumerate(lines[:500])]
            return header + "".join(numbered) + f"\n... (truncated, {len(lines) - 500} more lines)"
        numbered = [f"{i+1:4d} │ {line}" for i, line in enumerate(lines)]
        return header + "".join(numbered)


def write_file(path: str, content: str, **kwargs) -> str:
    """Write content to a file, creating parent directories."""
    p = Path(path).expanduser().resolve()
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"✓ Written {len(content)} bytes to {p}"
    except Exception as e:
        return f"Error writing to {p}: {e}"


def edit_file(path: str, old_text: str, new_text: str, **kwargs) -> str:
    """Replace exact text in a file."""
    p = Path(path).expanduser().resolve()
    if not p.exists():
        return f"Error: File not found: {p}"

    try:
        content = p.read_text(encoding="utf-8")
    except Exception as e:
        return f"Error reading {p}: {e}"

    count = content.count(old_text)
    if count == 0:
        return f"Error: Text not found in {p}. Make sure old_text matches exactly."
    
    new_content = content.replace(old_text, new_text, 1)
    p.write_text(new_content, encoding="utf-8")
    return f"✓ Replaced {count} occurrence(s) in {p}"


def list_directory(path: str, recursive: bool = False, **kwargs) -> str:
    """List directory contents."""
    p = Path(path).expanduser().resolve()
    if not p.exists():
        return f"Error: Directory not found: {p}"
    if not p.is_dir():
        return f"Error: Not a directory: {p}"

    entries = []
    try:
        if recursive:
            for item in sorted(p.rglob("*")):
                rel = item.relative_to(p)
                if item.is_dir():
                    entries.append(f"  📁 {rel}/")
                else:
                    size = item.stat().st_size
                    entries.append(f"  📄 {rel} ({_format_size(size)})")
        else:
            for item in sorted(p.iterdir()):
                if item.is_dir():
                    entries.append(f"  📁 {item.name}/")
                else:
                    size = item.stat().st_size
                    entries.append(f"  📄 {item.name} ({_format_size(size)})")
    except PermissionError:
        return f"Error: Permission denied: {p}"

    header = f"── {p}/ ({len(entries)} items) ──"
    return header + "\n" + "\n".join(entries) if entries else f"{header}\n  (empty)"


def search_files(pattern: str, path: str, file_pattern: str | None = None, case_insensitive: bool = True, **kwargs) -> str:
    """Search for pattern in files using pure Python (cross-platform)."""
    p = Path(path).expanduser().resolve()
    if not p.exists():
        return f"Error: Path not found: {p}"

    flags = re.IGNORECASE if case_insensitive else 0
    try:
        regex = re.compile(pattern, flags)
    except re.error as e:
        return f"Error: Invalid regex pattern: {e}"

    if file_pattern:
        files = list(p.rglob(file_pattern))
    elif p.is_file():
        files = [p]
    else:
        # Search all common text files if no pattern
        files = [f for f in p.rglob("*") if f.is_file()]

    results: list[str] = []
    match_count: int = 0
    
    # Heuristic to skip binaries
    def is_binary(file_path):
        try:
            with open(file_path, 'tr') as check_file:
                check_file.read(1024)
                return False
        except Exception:
            return True

    for f in files:
        if is_binary(f): continue
        try:
            with open(f, "r", encoding="utf-8", errors="ignore") as file_obj:
                for i, line in enumerate(file_obj):
                    if regex.search(line):
                        rel_path = f.relative_to(p) if p.is_dir() else f.name
                        results.append(f"{rel_path}:{i+1}:{line.strip()}")
                        match_count = match_count + 1
                        if match_count >= 50:
                            break
        except Exception:
             continue
        if match_count >= 50:
            break

    if not results:
         return f"No matches found for '{pattern}' in {p}"
         
    output = "\n".join(results)
    if match_count >= 50:
        output += "\n... (Reached limit of 50 matches)"
    return output


def find_files(pattern: str, path: str, **kwargs) -> str:
    """Find files matching a glob pattern."""
    p = Path(path).expanduser().resolve()
    if not p.exists():
        return f"Error: Path not found: {p}"

    matches = list(p.rglob(pattern))
    if not matches:
        return f"No files matching '{pattern}' in {p}"

    entries: list[str] = []
    for m in sorted(matches)[:50]:
        rel = m.relative_to(p)
        if m.is_file():
            entries.append(f"  📄 {rel}")
        else:
            entries.append(f"  📁 {rel}/")

    result = f"Found {len(matches)} match(es) for '{pattern}':\n" + "\n".join(entries)
    if len(matches) > 50:
        result += f"\n... ({len(matches) - 50} more)"
    return result


def _format_size(size: int) -> str:
    float_size: float = float(size)
    for unit in ["B", "KB", "MB", "GB"]:
        if float_size < 1024.0:
            return f"{float_size:.0f}{unit}" if unit == "B" else f"{float_size:.1f}{unit}"
        float_size /= 1024.0
    return f"{float_size:.1f}TB"


# ── Tool dispatcher ───────────────────────────────────────

TOOL_HANDLERS = {
    "read_file": read_file,
    "write_file": write_file,
    "edit_file": edit_file,
    "list_directory": list_directory,
    "search_files": search_files,
    "find_files": find_files,
}


__all__ = ["TOOL_SCHEMAS", "TOOL_HANDLERS"]
