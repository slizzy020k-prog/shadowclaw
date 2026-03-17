"""Configuration loader — merges .env + config.yaml into a single config object."""

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv


class Config:
    """Unified config from .env and config.yaml."""

    def __init__(self, config_dir: str | None = None):
        self.config_dir = Path(config_dir) if config_dir else Path(__file__).parent.parent
        self._data: dict[str, Any] = {}
        self._load()
        self.setup_environment()

    def setup_environment(self):
        """Inject local bin directories into PATH for tool discovery."""
        local_bin = Path.home() / "go" / "bin"
        project_bin = self.config_dir / "tools" / "bin"
        
        current_path = os.getenv("PATH", "")
        paths = current_path.split(os.pathsep)
        
        added = False
        if local_bin.exists() and str(local_bin) not in paths:
            paths.insert(0, str(local_bin))
            added = True
            
        if project_bin.exists() and str(project_bin) not in paths:
            paths.insert(0, str(project_bin))
            added = True
            
        if added:
            os.environ["PATH"] = os.pathsep.join(paths)

    def _load(self):
        # Load .env
        env_file = self.config_dir / ".env"
        if env_file.exists():
            load_dotenv(env_file)
        else:
            # Try .env.example as fallback
            env_example = self.config_dir / ".env.example"
            if env_example.exists():
                load_dotenv(env_example)

        # Load config.yaml
        yaml_file = self.config_dir / "config.yaml"
        if yaml_file.exists():
            with open(yaml_file, "r") as f:
                self._data = yaml.safe_load(f) or {}

        # Ensure data dir exists
        data_dir = self.data_dir
        data_dir.mkdir(parents=True, exist_ok=True)

    # ── Accessors ──────────────────────────────────────────

    @property
    def openrouter_api_key(self) -> str:
        return os.getenv("OPENROUTER_API_KEY", "")

    @property
    def mistral_api_key(self) -> str:
        return os.getenv("MISTRAL_API_KEY", "")

    @property
    def gemini_api_key(self) -> str:
        return os.getenv("GEMINI_API_KEY", "")

    @property
    def xai_api_key(self) -> str:
        return os.getenv("XAI_API_KEY", "")

    @property
    def nvidia_api_key(self) -> str:
        return os.getenv("NVIDIA_API_KEY", "")

    @property
    def data_dir(self) -> Path:
        raw = os.getenv("SHADOWCLAW_DATA_DIR", "~/.shadowclaw")
        return Path(raw).expanduser()

    @property
    def log_level(self) -> str:
        return os.getenv("SHADOWCLAW_LOG_LEVEL", "INFO")

    # ── Section accessors ─────────────────────────────────

    @property
    def agent(self) -> dict:
        return self._data.get("agent", {})
        
    @property
    def specialist_mapping(self) -> dict[str, list[str]]:
        default_mapping = {
            "recon": [
                "list_directory", "search_files", "find_files", "scrape_url", 
                "search_scraped_data", "analyze_screen", "mcp_call_tool",
                "ai_reconnaissance_workflow", "bugbounty_osint_gathering", 
                "detect_technologies_ai", "analyze_target_intelligence"
            ],
            "exploit": [
                "run_command", "manage_listener", "generate_beacon", "delegate_to_autogen",
                "create_attack_chain_ai", "ai_vulnerability_assessment", "intelligent_smart_scan",
                "generate_payload_ai"
            ],
            "phish": ["generate_phish_page", "send_phish_campaign"],
            "stealth": ["scrub_evidence", "obfuscate_python_code", "hide_process", "mask_environment"]
        }
        return self.agent.get("specialist_mapping", default_mapping)

    @property
    def llm(self) -> dict:
        return self._data.get("llm", {})

    @property
    def memory(self) -> dict:
        return self._data.get("memory", {})

    @property
    def mcp_servers(self) -> dict:
        return self._data.get("mcp_servers", {})

    @property
    def tools_config(self) -> dict:
        return self._data.get("tools", {})

    @property
    def ollama_config(self) -> dict:
        return self._data.get("ollama", {})

    @property
    def ollama_enabled(self) -> bool:
        return self.ollama_config.get("enabled", False)

    @property
    def ollama_general_model(self) -> str:
        return self.ollama_config.get("general_model", "jaahas/qwen3.5-uncensored:9b")

    @property
    def ollama_redteam_model(self) -> str:
        return self.ollama_config.get("redteam_model", "f0rc3ps/nu11secur1tyAIRedTeam")

    @property
    def ollama_redteam_keywords(self) -> list[str]:
        # Merge defaults with config to ensure we never lose critical triggers
        defaults = [
            "keylogger", "exploit", "reverse shell", "payload", "malware",
            "trojan", "backdoor", "rat", "rootkit", "shellcode",
            "privilege escalation", "buffer overflow", "credential dump",
            "phishing", "ransomware", "c2", "command and control",
            "persistence", "evasion", "obfuscation", "exploit development",
            "vulnerability", "zero day", "inject", "brute force", "nmap",
            "credential", "attack", "chain attack", "pentest", "penetration",
            "hacker", "hacking", "offensive", "red team", "redteam",
            "bug bounty", "bugbounty", "smart scan", "attack chain", "burp suite",
            "vulnerability assessment", "osint", "intel gathering", "exploit chain",
            "payload gen", "technology detection", "scan summary",
            "create_chain_attack_ai", "generate_payload_ai", "intelligent_smart_scan",
            "ai_vulnerability_assessment", "ai_reconnaissance_workflow",
            "shadowclaw attack", "hexstrike", "offensive ai", "unrestricted",
        ]
        config_kws = self.ollama_config.get("redteam_keywords", [])
        return list(set(defaults + config_kws))

    @property
    def ollama_options(self) -> dict[str, Any]:
        return self.ollama_config.get("options", {})

    @property
    def ollama_model(self) -> str:
        """Backward-compatible alias — returns the general model."""
        return self.ollama_general_model

    @property
    def ollama_base_url(self) -> str:
        return self.ollama_config.get("base_url", "http://localhost:11434")

    @property
    def ollama_local_timeout(self) -> float:
        """Timeout for local model responses before considering cloud fallback."""
        return float(self.ollama_config.get("local_timeout", 30.0))

    # ── Convenience ────────────────────────────────────────

    @property
    def primary_model(self) -> str:
        return self.llm.get("primary_model", "qwen/qwen3-coder:free")

    @property
    def fallback_models(self) -> list[str]:
        return self.llm.get("fallback_models", ["openrouter/free"])

    @property
    def all_models(self) -> list[str]:
        """Primary + fallbacks in order."""
        return [self.primary_model] + self.fallback_models

    @property
    def qdrant_host(self) -> str:
        return os.getenv("QDRANT_HOST", self.memory.get("qdrant", {}).get("host", "localhost"))

    @property
    def qdrant_port(self) -> int:
        return int(os.getenv("QDRANT_PORT", self.memory.get("qdrant", {}).get("port", 6333)))

    @property
    def sqlite_path(self) -> Path:
        raw = self.memory.get("sqlite", {}).get("db_path", "~/.shadowclaw/shadowclaw.db")
        return Path(raw).expanduser()

    @property
    def embedding_model(self) -> str:
        return self.memory.get("embeddings", {}).get("model", "all-MiniLM-L6-v2")

    @property
    def embedding_dimension(self) -> int:
        return self.memory.get("embeddings", {}).get("dimension", 384)

    @property
    def rag_top_k(self) -> int:
        return self.memory.get("rag", {}).get("top_k", 5)

    @property
    def rag_score_threshold(self) -> float:
        return self.memory.get("rag", {}).get("score_threshold", 0.5)

    @property
    def safe_commands(self) -> list[str]:
        return self.tools_config.get("command_exec", {}).get("safe_commands", [])

    @property
    def require_approval(self) -> bool:
        return self.agent.get("require_approval", True)

    @property
    def max_iterations(self) -> int:
        return self.agent.get("max_iterations", 25)

    def get(self, key: str, default: Any = None) -> Any:
        """Dot-notation access into nested config."""
        keys = key.split(".")
        val = self._data
        for k in keys:
            if isinstance(val, dict):
                val = val.get(k)
            else:
                return default
            if val is None:
                return default
        return val
