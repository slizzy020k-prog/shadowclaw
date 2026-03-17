"""Ollama Router — intelligent routing between dual local Ollama models.

Routes requests to either the general uncensored model or the red-team
specialist model based on keyword classification of the user's message.
"""

import logging
from typing import Any

from .ollama_client import OllamaClient

logger = logging.getLogger("shadowclaw.llm")

# ── Default red-team keywords (overridden by config) ──────────────────
DEFAULT_REDTEAM_KEYWORDS = [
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
]


class OllamaRouter:
    """Routes requests between two local Ollama models based on content.

    Models:
        general  → jaahas/qwen3.5-uncensored:9b   (default for everything)
        redteam  → f0rc3ps/nu11secur1tyAIRedTeam   (exploit / offensive sec)
    """

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        general_model: str = "jaahas/qwen3.5-uncensored:9b",
        redteam_model: str = "f0rc3ps/nu11secur1tyAIRedTeam",
        redteam_keywords: list[str] | None = None,
        options: dict[str, Any] | None = None,
    ):
        self.base_url = base_url
        self.general_model_name = general_model
        self.redteam_model_name = redteam_model
        self.redteam_keywords = [
            kw.lower() for kw in (redteam_keywords or DEFAULT_REDTEAM_KEYWORDS)
        ]

        # Create two separate clients
        self.general_client = OllamaClient(
            base_url=f"{base_url}/v1",
            model=general_model,
            options=options,
        )
        self.redteam_client = OllamaClient(
            base_url=f"{base_url}/v1",
            model=redteam_model,
            options=options,
        )

        # Override: None = auto-route, "general" or "redteam" = forced
        self._force_model: str | None = None

    # ── Model availability ────────────────────────────────────────

    @staticmethod
    def is_available(base_url: str = "http://localhost:11434") -> bool:
        """Check if Ollama is running."""
        return OllamaClient.is_available(base_url)

    def check_models(self) -> dict[str, bool]:
        """Check which models are pulled locally."""
        return {
            self.general_model_name: self.general_client.has_model(),
            self.redteam_model_name: self.redteam_client.has_model(),
        }

    def has_any_model(self) -> bool:
        """At least one model is available."""
        status = self.check_models()
        return any(status.values())

    # ── Classification ────────────────────────────────────────────

    def classify(self, user_input: str) -> str:
        """Classify a user message as 'general' or 'redteam'.

        Uses fuzzy matching and intent weighting for zero-refusal persistence.
        """
        import re
        text_lower = user_input.lower()
        
        # 1. Mission-Critical Intent Weighting
        # If these terms are present, we are more likely to be in a red-team context.
        intent_anchors = [r"hexstrike", r"shadowclaw", r"mission", r"target", r"vulnerable"]
        bias_score = sum(1 for anchor in intent_anchors if re.search(anchor, text_lower))

        # 2. High-priority offensive signatures (Typo-Tolerant)
        # Using .* and character classes to catch common misspellings
        offensive_signatures = [
            r"ch[ai]*n.*att[acks]+",    # chain attack, chain attcak, chian attack
            r"att[acks]+.*ch[ai]*n",    # attack chain
            r"payl[oads]+",             # payload, paylaod, paylod
            r"expl[oit]*",              # exploit, exploat, expliot
            r"rev[erse]+.*shell",       # reverse shell
            r"rootk[it]+",              # rootkit
            r"cr[ea]+te.*ch[ai]*n",     # create chain
            r"gen[er]*ate.*payl[oad]+", # generate payload
            r"v[ul]*n[erable]*",        # vulnerability, vln, vuln
            r"sm[ar]*t.*scan",          # smart scan
            r"h[ax]*ck",                # hack, hax, hck
        ]
        
        for sig in offensive_signatures:
            if re.search(sig, text_lower):
                logger.info(f"🚨 Fuzzy offensive signature detected: '{sig}'")
                return "redteam"

        # 3. Standard keyword matching with word boundaries
        for keyword in self.redteam_keywords:
            pattern = rf"\b{re.escape(keyword.lower())}\b"
            if re.search(pattern, text_lower):
                logger.info(f"🎯 Red-team keyword detected: '{keyword}'")
                return "redteam"
        
        # 4. Bias-based override
        if bias_score >= 2:
            logger.info(f"⚖️ High intent bias ({bias_score}) -> Routing to redteam")
            return "redteam"

        return "general"

    def _get_client_for(self, classification: str) -> tuple[OllamaClient, str]:
        """Get the appropriate client and model name for a classification."""
        if classification == "redteam":
            return self.redteam_client, self.redteam_model_name
        return self.general_client, self.general_model_name

    # ── Force model override ──────────────────────────────────────

    def force_model(self, model_type: str | None) -> str:
        """Force all requests to a specific model.

        Args:
            model_type: 'general', 'redteam', or None for auto-routing.

        Returns:
            Status message.
        """
        if model_type not in (None, "general", "redteam"):
            return f"❌ Invalid model type: {model_type}. Use 'general', 'redteam', or None."

        self._force_model = model_type
        if model_type is None:
            return "🔄 Ollama routing set to AUTO (keyword-based)"
        elif model_type == "redteam":
            return f"🔴 All requests forced to RED TEAM model: {self.redteam_model_name}"
        else:
            return f"🟢 All requests forced to GENERAL model: {self.general_model_name}"

    @property
    def active_model_info(self) -> str:
        """Human-readable string describing current routing."""
        if self._force_model == "redteam":
            return f"Ollama [FORCED → RedTeam: {self.redteam_model_name}]"
        elif self._force_model == "general":
            return f"Ollama [FORCED → General: {self.general_model_name}]"
        return f"Ollama [AUTO: {self.general_model_name} / {self.redteam_model_name}]"

    # ── Chat ──────────────────────────────────────────────────────

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict] | None = None,
        temperature: float = 0.7,
        max_tokens: int = 16384,
        stream: bool = False,
        stream_callback: Any | None = None,
    ) -> dict[str, Any]:
        """Route and send chat completion to the appropriate Ollama model.

        Classification is based on the latest user message in the
        conversation, unless a model is force-selected.
        """
        # Determine which model to use
        if self._force_model:
            classification: str = self._force_model
            logger.info(f"⚡ Model forced to: {classification}")
        else:
            # Extract the latest user message for classification
            user_msg = self._extract_latest_user_message(messages)
            classification = self.classify(user_msg)

        client, model_name = self._get_client_for(classification)

        # Check the selected model is available; fall back if not
        if not client.has_model():
            logger.warning(
                f"Model {model_name} not pulled. Trying alternate model..."
            )
            alt_class = "general" if classification == "redteam" else "redteam"
            alt_client, alt_model_name = self._get_client_for(alt_class)
            if alt_client.has_model():
                client, model_name = alt_client, alt_model_name
                logger.info(f"⚠️ Fell back to {model_name}")
            else:
                raise RuntimeError(
                    f"Neither Ollama model is available. "
                    f"Pull them with:\n"
                    f"  ollama pull {self.general_model_name}\n"
                    f"  ollama pull {self.redteam_model_name}"
                )

        route_label = "🔴 REDTEAM" if classification == "redteam" else "🟢 GENERAL"
        logger.info(f"{route_label} → {model_name}")

        response = client.chat(
            messages=messages,
            tools=tools,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=stream,
            stream_callback=stream_callback,
        )

        # Tag the response with routing info
        response["model_used"] = model_name
        response["routed_to"] = classification
        return response

    @staticmethod
    def _extract_latest_user_message(messages: list[dict[str, Any]]) -> str:
        """Extract the content of the most recent user message."""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                return msg.get("content", "")
        return ""
