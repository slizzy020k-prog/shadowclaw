import pytest
import os
from pathlib import Path
from unittest.mock import patch, MagicMock
from shadowclaw.tools.stealth_tools import scrub_evidence, obfuscate_python_code

def test_scrub_evidence_paths():
    with patch("subprocess.run") as mock_run, \
         patch("pathlib.Path.exists") as mock_exists, \
         patch("builtins.open", MagicMock()):
        
        mock_exists.return_value = True
        result = scrub_evidence(level="standard")
        assert "Evidence scrubbing complete" in result

def test_obfuscate_python_code(tmp_path):
    script = tmp_path / "test.py"
    script.write_text("print('hello')")
    
    result = obfuscate_python_code(str(script))
    assert "Successfully applied basic evasion" in result
    
    content = script.read_text()
    assert "base64" in content
    assert "exec" in content
    assert "print('hello')" not in content
