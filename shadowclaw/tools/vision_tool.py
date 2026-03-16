"""Vision Tool — allows ShadowClaw to capture and analyze screenshots."""

import base64
import logging
import os
import time
from io import BytesIO
from pathlib import Path
from typing import Any


import requests
from PIL import Image

from ..config import Config

logger = logging.getLogger("shadowclaw.tools")

def _get_screenshot():
    """Lazy-load and capture screenshot to avoid fatal errors on headless systems."""
    try:
        import pyautogui
        return pyautogui.screenshot()
    except Exception as e:
        logger.error(f"Failed to load pyautogui or capture screen: {e}")
        raise ImportError("GUI dependencies (pyautogui/tkinter) missing. Please install python3-tk.")

def capture_screen_and_analyze(prompt: str, model: str = "llama3.2-vision", **kwargs) -> str:
    """
    Captures a full screenshot of the current display and analyzes it using a vision LLM via Ollama.
    
    Args:
        prompt: What to look for or analyze in the screenshot.
        model: The vision-capable model to use (default: llama3.2-vision).
    """
    try:
        config = Config()
        # Use configured vision model if default is provided
        if model == "llama3.2-vision":
            model = config.get("ollama.vision_model", "llama3.2-vision")

        # 1. Capture screenshot
        logger.info("Capturing screen...")
        screenshot = _get_screenshot()
        
        # 2. Save to buffer and encode to base64
        buffered = BytesIO()
        screenshot.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
        
        # 3. Call Ollama Vision API
        # Note: We use the native Ollama API for vision as it's most reliable for images
        config = Config()
        url = f"{config.ollama_base_url}/api/generate"
        
        payload = {
            "model": model,
            "prompt": prompt,
            "images": [img_str],
            "stream": False,
            "options": {
                "num_ctx": 4096,
                "num_predict": 512,
            }
        }
        
        logger.info(f"Sending screenshot to vision model: {model}")
        response = requests.post(url, json=payload, timeout=60)
        
        if response.status_code == 404:
            return f"Error: Vision model '{model}' not found. Please run 'ollama pull {model}'"
        
        response.raise_for_status()
        result = response.json()
        
        return f"Desktop Analysis:\n{result.get('response', 'No response from model.')}"

    except Exception as e:
        logger.error(f"Vision tool failed: {e}")
        return f"Vision operation failed: {e}"

def describe_window(window_title_part: str, prompt: str, model: str = "llama3.2-vision", **kwargs) -> str:
    """
    Attempts to find a window by title, screenshot only that area, and analyze it.
    (Requires an X11/Wayland environment where window geometry can be queried).
    """
    # For now, we fallback to full screen as windowed capture is platform-dependent
    return capture_screen_and_analyze(f"Focusing on window containing '{window_title_part}': {prompt}", model)
