"""
Persist pipeline state to backend/data/jobs/{jobId}.json.
Runner is responsible for updating DB; this module only handles local JSON.
"""

import json
import logging
import os
from typing import Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


def _jobs_dir(base_path: str) -> str:
    """Get jobs directory. Uses new data/jobs structure if available, falls back to old structure."""
    # Try new structure first
    new_path = Path(base_path) / "data" / "jobs"
    if new_path.exists() or Path(base_path) / "data" / "uploads".exists():
        return str(new_path)
    # Fallback to old structure for backward compatibility
    return os.path.join(base_path, "pipeline_jobs")


def checkpoint_path(job_id: str, base_path: str) -> str:
    d = _jobs_dir(base_path)
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f"{job_id}.json")


def artifacts_dir(job_id: str, base_path: str) -> str:
    d = os.path.join(_jobs_dir(base_path), job_id, "artifacts")
    os.makedirs(d, exist_ok=True)
    return d


def job_dir(job_id: str, base_path: str) -> str:
    d = os.path.join(_jobs_dir(base_path), job_id)
    os.makedirs(d, exist_ok=True)
    return d


def load_checkpoint(job_id: str, base_path: str) -> Optional[dict]:
    path = checkpoint_path(job_id, base_path)
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.warning("Failed to load checkpoint %s: %s", path, e)
        return None


def save_checkpoint(job_id: str, data: dict, base_path: str) -> str:
    path = checkpoint_path(job_id, base_path)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    logger.info("Checkpoint saved for job %s", job_id)
    return path
