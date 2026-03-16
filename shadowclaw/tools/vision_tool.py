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
    """Lazy-load and capture screenshot to avoid fatal errors on headless systems.
    Handles Wayland fallback using 'grim'.
    """
    # 1. Try PyAutoGUI (scrot-based, X11)
    try:
        import pyautogui
        return pyautogui.screenshot()
    except Exception as e:
        error_msg = str(e)
        if "Wayland" in error_msg or "gnome-screenshot" in error_msg:
            logger.info("Wayland detected. Falling back to 'grim' for screen capture.")
            try:
                # Use grim to capture to a temp file
                import subprocess
                from PIL import Image
                temp_path = "/tmp/shadowclaw_screenshot.png"
                subprocess.run(["grim", temp_path], check=True, capture_output=True)
                img = Image.open(temp_path)
                # Load into memory and delete temp file
                img.load()
                if os.path.exists(temp_path):
                    os.remove(temp_path)
                return img
            except Exception as ge:
                logger.error(f"Grim fallback failed: {ge}")
                raise ImportError(f"Wayland capture failed. Please install 'grim'. Error: {ge}")
        
        logger.error(f"Failed to load pyautogui or capture screen: {e}")
        raise ImportError(f"GUI dependencies missing or incompatible. Please install python3-tk/scrot/grim. Error: {e}")

def capture_screen_and_analyze(prompt: str = "Describe the current screen content in detail.", model: str = "llama3.2-vision", **kwargs) -> str:
    """
    Captures a full screenshot of the current display and analyzes it using a vision LLM via Ollama.
    
    Args:
        prompt: What to look for or analyze in the screenshot (optional).
        model: The vision-capable model to use (default: llama3.2-vision).
    """
    # Safeguard against empty prompt from malformed JSON
    if not prompt or not isinstance(prompt, str) or len(prompt.strip()) == 0:
        prompt = "Describe the current screen content in detail."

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
