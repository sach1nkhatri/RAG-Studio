"""
Non-streaming LM Studio chat completion for pipeline (summarization, etc.).
"""
import logging
import os
from typing import List, Dict, Any

import requests

logger = logging.getLogger(__name__)


def chat_completion(
    base_url: str,
    model: str,
    messages: List[Dict[str, str]],
    temperature: float = 0.3,
    max_tokens: int = 1024,
    timeout: int = 120,
) -> str:
    """
    Call LM Studio /v1/chat/completions (stream=False). Returns content string.
    """
    url = f"{base_url.rstrip('/')}/v1/chat/completions"
    payload = {
        "model": model,
        "stream": False,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    try:
        resp = requests.post(url, json=payload, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        choice = data.get("choices", [{}])[0]
        return (choice.get("message") or {}).get("content", "").strip()
    except requests.RequestException as e:
        logger.warning("LM Studio chat request failed: %s", e)
        raise RuntimeError(
            f"LM Studio chat failed: {e}. Ensure LM Studio is running and the chat model is loaded."
        ) from e
