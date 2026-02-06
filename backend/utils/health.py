"""
Enhanced health check utilities: LM Studio model detection, FAISS permissions, disk space.
"""
import logging
import os
import shutil
from typing import Dict, Optional

import requests

logger = logging.getLogger(__name__)


def check_lm_studio_models(base_url: str, embed_model: Optional[str] = None, chat_model: Optional[str] = None) -> Dict[str, bool]:
    """
    Check if LM Studio has embed and chat models loaded.
    Returns { embedModelLoaded: bool, chatModelLoaded: bool }.
    """
    result = {"embedModelLoaded": False, "chatModelLoaded": False}
    try:
        resp = requests.get(f"{base_url.rstrip('/')}/v1/models", timeout=5)
        if resp.status_code == 200:
            models = resp.json().get("data", [])
            model_ids = [m.get("id", "") for m in models]
            if embed_model:
                result["embedModelLoaded"] = any(embed_model.lower() in mid.lower() for mid in model_ids)
            if chat_model:
                result["chatModelLoaded"] = any(chat_model.lower() in mid.lower() for mid in model_ids)
    except Exception as e:
        logger.warning("LM Studio models check failed: %s", e)
    return result


def check_faiss_permissions(index_dir: str) -> Dict[str, bool]:
    """
    Check FAISS index directory read/write permissions.
    Returns { readable: bool, writable: bool }.
    """
    result = {"readable": False, "writable": False}
    try:
        if os.path.exists(index_dir):
            result["readable"] = os.access(index_dir, os.R_OK)
            result["writable"] = os.access(index_dir, os.W_OK)
        else:
            try:
                os.makedirs(index_dir, exist_ok=True)
                result["readable"] = True
                result["writable"] = True
            except Exception:
                pass
    except Exception as e:
        logger.warning("FAISS permissions check failed: %s", e)
    return result


def check_disk_space(path: str, min_gb: float = 1.0) -> Dict[str, any]:
    """
    Check disk free space at path.
    Returns { freeGB: float, totalGB: float, sufficient: bool }.
    """
    result = {"freeGB": 0.0, "totalGB": 0.0, "sufficient": False}
    try:
        stat = shutil.disk_usage(path)
        free_gb = stat.free / (1024 ** 3)
        total_gb = stat.total / (1024 ** 3)
        result["freeGB"] = round(free_gb, 2)
        result["totalGB"] = round(total_gb, 2)
        result["sufficient"] = free_gb >= min_gb
    except Exception as e:
        logger.warning("Disk space check failed: %s", e)
    return result
