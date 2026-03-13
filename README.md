# 🐾 ShadowClaw Agent

![ShadowClaw Logo](https://img.shields.io/badge/Status-Active-success) ![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![License](https://img.shields.io/badge/License-MIT-green)

**ShadowClaw** is a fully autonomous, multi-agent cybersecurity and system administration framework. Built from the ground up for offensive security research and advanced automation, it operates directly on the host OS with advanced memory retrieval, self-correcting logic, and censorship-bypassing LLM routing.

---

## 🔥 Key Features

### 1. Hybrid LLM Routing Engine (Censorship Bypass)
Standard LLMs (like Claude, GPT-4, or OpenRouter models) are notoriously difficult to use for penetration testing or exploit development because they trip alignment/safety filters.
ShadowClaw uses a custom `OllamaRouter` to keyword-classify requests:
- **General Tasks:** Routes to fast, capable cloud models (via OpenRouter).
- **Red-Team Tasks:** Automatically diverts sensitive payloads (exploits, reverse shells, etc.) to a specialized, uncensored local model (e.g., `qwen3.5-uncensored` or `f0rc3ps/nu11secur1tyAIRedTeam`) running on Ollama.

### 2. Autonomous Multi-Agent Swarm (`pyautogen`)
When ShadowClaw encounters a complex, recursive coding challenge, it delegates the task to its internal AutoGen swarm (`ShadowClaw_Coder` and `ShadowClaw_Executor`).
These two sub-agents converse, write code, execute it locally, parse the output for errors, and self-correct until the script successfully compiles and runs.

### 3. Advanced Web Scraping & Bot Evasion
Most AI agents use basic HTTP requests (`requests` or `BeautifulSoup`) to read the web, which get instantly blocked by Cloudflare, DataDome, and WAFs.
ShadowClaw integrates **Scrapling** and **Playwright** to spin up headless Chromium instances with stealth fingerprints. It can bypass enterprise-grade bot protection (like Sannysoft) to scrape, parse into Markdown, and ingest target data into vector memory.

### 4. Reinforcement Learning Telemetry
Through **Agent Lightning**, ShadowClaw logs `(State, Action, Reward)` pairs to `.jsonl` files every time it executes a tool. This telemetry builds a proprietary dataset of *how to successfully navigate linux and hack systems*, allowing you to fine-tune your local Ollama models (via DPO or PPO) in the future.

### 5. Persistent Qdrant Memory
All conversations, scraped websites, and knowledge items are chunked, embedded using `sentence-transformers/all-MiniLM-L6-v2`, and stored in a local Qdrant Vector Database. ShadowClaw dynamically searches this database when it needs context.

---

## 🛠️ Installation

### Linux / WSL (Recommended)
ShadowClaw was built natively for Linux. For Debian/Arch based systems, simply run the setup script to bootstrap the Python venv, dependencies, Qdrant, and Ollama.

```bash
git clone https://github.com/slizzy020k-prog/shadowclaw.git
cd shadowclaw
chmod +x install.sh
./install.sh
```

### Windows (Native)
We provide a PowerShell installation script to bootstrap the virtual environment and install Playwright natively on Windows.

> **Note:** To run ShadowClaw natively on Windows, you must separately install:
> 1. [Ollama natively for Windows](https://ollama.com/download/windows)
> 2. [Docker Desktop](https://www.docker.com/products/docker-desktop/) (to run the Qdrant database: `docker run -p 6333:6333 qdrant/qdrant`)

Run the bootstrapper as an Administrator:
```powershell
git clone https://github.com/slizzy020k-prog/shadowclaw.git
cd shadowclaw
.\install.ps1
```

---

## 🚀 Usage

First, copy the example environment file and add your OpenRouter API key so the primary routing engine can function:
```bash
cp .env.example .env
# Edit .env and insert your OPENROUTER_API_KEY
```

Start the interactive agent loop:
```bash
python -m shadowclaw
```
*(Or if using the venv directly: `./venv/bin/python -m shadowclaw`)*

Ask it to perform a task:
* *"Scrape https://bot.sannysoft.com using the scrapling engine and extract the headers."*
* *"Write a reverse shell using the internal autogen swarm."*
* *"Search your memory for the SSH credentials we found yesterday."*

---

## ⚠️ Disclaimer
**ShadowClaw is built strictly for authorized security research, penetration testing, and system administration.** The developers assume no liability and are not responsible for any misuse, damage, or illegal activities caused by this software. Do not use ShadowClaw against any network or system without explicit, written permission from the owner.
