import pytest
from unittest.mock import MagicMock
from shadowclaw.core.tool_registry import ToolRegistry

def test_tool_registry_registration():
    registry = ToolRegistry()
    
    schemas = [{"type": "function", "function": {"name": "test_tool"}}]
    def test_handler(x): return x * 2
    
    registry.register_module_tools(schemas, {"test_tool": test_handler})
    
    assert "test_tool" in registry.tool_names
    assert registry.schemas == schemas

def test_tool_registry_execution():
    registry = ToolRegistry()
    def test_handler(x): return x * 2
    registry.register_module_tools([], {"test_tool": test_handler})
    
    result = registry.execute("test_tool", {"x": 5})
    assert result == "10"

def test_tool_registry_context_injection():
    registry = ToolRegistry()
    def test_handler(x, context_val=None): 
        return f"{x}-{context_val}"
    
    registry.register_module_tools([], {"test_tool": test_handler})
    registry.set_context(context_val="secret")
    
    result = registry.execute("test_tool", {"x": "data"})
    assert result == "data-secret"

def test_tool_registry_unknown_tool():
    registry = ToolRegistry()
    result = registry.execute("ghost", {})
    assert "Error: Unknown tool" in result
