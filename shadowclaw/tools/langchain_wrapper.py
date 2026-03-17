"""LangChain Tool Wrapper — dynamically wraps LangChain community tools."""

import logging
from typing import Any, List, Optional

logger = logging.getLogger("shadowclaw.tools")

TOOL_SCHEMAS = []
TOOL_HANDLERS = {}

class LangChainWrapper:
    """Wraps LangChain tools into ShadowClaw format."""
    
    def __init__(self, tools: List[Any]):
        self.tools = {t.name: t for t in tools}
        
    def get_schemas(self) -> List[dict]:
        schemas = []
        for name, tool in self.tools.items():
            schema = {
                "type": "function",
                "function": {
                    "name": f"lc_{name}",
                    "description": tool.description,
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "The input query for the tool"
                            }
                        },
                        "required": ["query"]
                    }
                }
            }
            schemas.append(schema)
        return schemas

    def get_handlers(self) -> dict:
        handlers = {}
        for name, tool in self.tools.items():
            # We use a closure to capture the tool instance
            def create_handler(t):
                def handler(query: str, **kwargs) -> str:
                    try:
                        return t.run(query)
                    except Exception as e:
                        return f"❌ LangChain tool {t.name} failed: {e}"
                return handler
            
            handlers[f"lc_{name}"] = create_handler(tool)
        return handlers

# Example initialization with some common community tools
try:
    import warnings
    # Suppress the LangChain Pydantic V1 compatibility warning for Python 3.14
    warnings.filterwarnings("ignore", message="Core Pydantic V1 functionality isn't compatible with Python 3.14")
    
    from langchain_community.tools import BaseTool
    from langchain_community.tools.ddg_search.tool import DuckDuckGoSearchRun
    from langchain_community.tools.wikipedia.tool import WikipediaQueryRun
    from langchain_community.utilities.wikipedia import WikipediaAPIWrapper
    
    _wrapped = LangChainWrapper([
        DuckDuckGoSearchRun(),
        WikipediaQueryRun(api_wrapper=WikipediaAPIWrapper())
    ])
    
    TOOL_SCHEMAS = _wrapped.get_schemas()
    TOOL_HANDLERS = _wrapped.get_handlers()
    logger.info(f"Loaded {len(TOOL_SCHEMAS)} LangChain community tools.")
except ImportError as e:
    logger.warning(f"LangChain community tools not found or incomplete: {e}. Wrapper inactive.")
except Exception as e:
    logger.error(f"Failed to initialize LangChain wrapper: {e}")
