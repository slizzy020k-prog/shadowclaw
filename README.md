# 🔱 ShadowClaw

**Autonomous AI Coding & Pentesting Agent** with persistent memory, RAG, MCP Server integration, and free OpenRouter model cycling.

## Features

| Feature | Description |
|---------|-------------|
| 🤖 **AI Brain** | OpenRouter-powered with automatic cycling through all free models |
| 💾 **Memory** | Qdrant vector DB + SQLite — remembers past conversations |
| 🧠 **RAG** | Retrieval-Augmented Generation — finds relevant context from memory |
| 📁 **File Ops** | Read, write, edit, search files on your system |
| ⚡ **Commands** | Run any shell command with mandatory approval for dangerous ops |
| 🕷️ **Web Scraping** | Crawl4AI scraping with auto-storage in vector DB |
| 🔌 **MCP Servers** | Kali MCP + Hexstrike AI MCP for 150+ pentesting tools |
| 🖥️ **Rich CLI** | Beautiful terminal interface with markdown rendering |

## Quick Start

```bash
# 1. Install
chmod +x install.sh
./install.sh

# 2. Set your API key
# Edit .env and add your OpenRouter API key (free at https://openrouter.ai)

# 3. Run
source venv/bin/activate
python -m shadowclaw
```

## Model Chain

ShadowClaw automatically cycles through free models on failure:

1. **Qwen3-Coder** (primary)
2. DeepSeek Coder
3. Llama 3.3 70B
4. Gemini 2.0 Flash
5. Devstral 2
6. Nemotron 3 Super
7. Gemma 3 27B
8. `openrouter/free` (auto-router)

## Architecture

```
shadowclaw/
├── cli.py              # Rich terminal UI
├── config.py           # Config loader
├── core/
│   ├── agent.py        # Main agent loop
│   ├── system_prompt.py
│   └── tool_registry.py
├── llm/
│   ├── openrouter.py   # OpenRouter API client
│   ├── model_cycler.py # Free model fallback
│   └── tool_calling.py
├── memory/
│   ├── qdrant_store.py # Vector memory
│   ├── sqlite_store.py # Structured storage
│   ├── embeddings.py   # Local embeddings
│   └── rag.py          # RAG pipeline
└── tools/
    ├── file_ops.py     # File operations
    ├── command_exec.py # Command runner
    ├── web_scraper.py  # Crawl4AI
    └── mcp_client.py   # MCP server connector
```

## Commands

| Command | Description |
|---------|-------------|
| `/help` | Show help |
| `/status` | Session info |
| `/models` | Model chain |
| `/tools` | Available tools |
| `/mcp` | MCP servers |
| `/clear` | Clear history |
| `/exit` | Quit |

## Requirements

- Python 3.10+
- Docker (for Qdrant, optional)
- OpenRouter API key (free)
- Node.js (for MCP servers, optional)

## License

MIT
