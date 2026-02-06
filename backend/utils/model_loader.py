"""
LM Studio model loading utilities for automatic model loading on startup.
"""
import logging
import time
from typing import Optional

import requests

logger = logging.getLogger(__name__)


def load_lm_studio_model(base_url: str, model_name: str, timeout: int = 300) -> bool:
    """
    Load a model in LM Studio via REST API.
    
    Tries multiple API endpoints in order:
    1. POST /lmstudio/load (LM Studio REST API)
    2. POST /v1/models/load (OpenAI-compatible)
    
    Args:
        base_url: LM Studio base URL (e.g., http://localhost:1234)
        model_name: Model identifier/name to load
        timeout: Maximum time to wait for model to load (seconds)
    
    Returns:
        True if model loaded successfully, False otherwise
    """
    base = base_url.rstrip('/')
    
    # Try different API endpoints
    endpoints = [
        f"{base}/lmstudio/load",  # LM Studio REST API
        f"{base}/v1/models/load",  # OpenAI-compatible
    ]
    
    payload = {
        "model": model_name
    }
    
    for load_url in endpoints:
        try:
            logger.info("Attempting to load model '%s' via %s...", model_name, load_url)
            resp = requests.post(load_url, json=payload, timeout=30)
            
            if resp.status_code in (200, 201, 202):
                logger.info("Model '%s' load request accepted (status %d)", model_name, resp.status_code)
                # Wait for model to actually load by checking /v1/models
                return _wait_for_model(base_url, model_name, timeout)
            elif resp.status_code == 404:
                # Endpoint doesn't exist, try next one
                logger.debug("Endpoint %s not found (404), trying next...", load_url)
                continue
            else:
                logger.warning("Failed to load model '%s' via %s: status %d, response: %s", 
                             model_name, load_url, resp.status_code, resp.text[:200])
                continue
                
        except requests.exceptions.Timeout:
            logger.warning("Timeout loading model '%s' via %s", model_name, load_url)
            continue
        except requests.exceptions.ConnectionError:
            logger.error("Cannot connect to LM Studio at %s", base_url)
            return False
        except Exception as e:
            logger.debug("Error trying %s: %s", load_url, e)
            continue
    
    # If we get here, all endpoints failed
    logger.error("Failed to load model '%s' via any available endpoint", model_name)
    logger.info("Please ensure LM Studio is running and the model '%s' is available", model_name)
    return False


def _wait_for_model(base_url: str, model_name: str, timeout: int = 300) -> bool:
    """
    Wait for a model to appear in the loaded models list.
    
    Args:
        base_url: LM Studio base URL
        model_name: Model name to wait for
        timeout: Maximum time to wait (seconds)
    
    Returns:
        True if model is loaded, False if timeout
    """
    start_time = time.time()
    check_interval = 2  # Check every 2 seconds
    
    while time.time() - start_time < timeout:
        try:
            resp = requests.get(f"{base_url.rstrip('/')}/v1/models", timeout=5)
            if resp.status_code == 200:
                models = resp.json().get("data", [])
                model_ids = [m.get("id", "") for m in models]
                
                # Check if model is loaded (case-insensitive partial match)
                if any(model_name.lower() in mid.lower() for mid in model_ids):
                    logger.info("Model '%s' is now loaded", model_name)
                    return True
                    
            time.sleep(check_interval)
        except Exception as e:
            logger.debug("Error checking model status: %s", e)
            time.sleep(check_interval)
    
    logger.warning("Timeout waiting for model '%s' to load (waited %d seconds)", 
                  model_name, timeout)
    return False


def ensure_models_loaded(base_url: str, embed_model: Optional[str] = None, 
                        chat_model: Optional[str] = None, 
                        load_timeout: int = 300) -> dict:
    """
    Ensure required models are loaded in LM Studio. Loads them if not already loaded.
    
    Args:
        base_url: LM Studio base URL
        embed_model: Embedding model name (required)
        chat_model: Chat model name (required)
        load_timeout: Maximum time to wait for each model to load (seconds)
    
    Returns:
        Dictionary with load status: { embedModelLoaded: bool, chatModelLoaded: bool }
    """
    result = {"embedModelLoaded": False, "chatModelLoaded": False}
    
    # Check current loaded models
    try:
        resp = requests.get(f"{base_url.rstrip('/')}/v1/models", timeout=10)
        if resp.status_code == 200:
            models = resp.json().get("data", [])
            model_ids = [m.get("id", "") for m in models]
            
            # Check if models are already loaded
            if embed_model:
                result["embedModelLoaded"] = any(
                    embed_model.lower() in mid.lower() for mid in model_ids
                )
            if chat_model:
                result["chatModelLoaded"] = any(
                    chat_model.lower() in mid.lower() for mid in model_ids
                )
    except Exception as e:
        logger.warning("Failed to check current models: %s", e)
    
    # Load embedding model if not loaded
    if embed_model and not result["embedModelLoaded"]:
        logger.info("Embedding model '%s' not loaded, attempting to load...", embed_model)
        result["embedModelLoaded"] = load_lm_studio_model(base_url, embed_model, load_timeout)
    elif embed_model:
        logger.info("Embedding model '%s' is already loaded", embed_model)
    
    # Load chat model if not loaded
    if chat_model and not result["chatModelLoaded"]:
        logger.info("Chat model '%s' not loaded, attempting to load...", chat_model)
        result["chatModelLoaded"] = load_lm_studio_model(base_url, chat_model, load_timeout)
    elif chat_model:
        logger.info("Chat model '%s' is already loaded", chat_model)
    
    return result
