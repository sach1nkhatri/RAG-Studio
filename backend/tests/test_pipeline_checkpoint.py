"""
Minimal tests for pipeline checkpoint and resume logic.
Run from backend dir: python -m pytest tests/ -v
"""
import os
import tempfile
import sys

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag.pipeline.checkpoint import (
    checkpoint_path,
    load_checkpoint,
    save_checkpoint,
    artifacts_dir,
)
from rag.pipeline.config import get_pipeline_config, COMPUTE_MODES
from rag.pipeline.runner import run_pipeline  # noqa: F401 - for structure


def test_checkpoint_save_and_load():
    with tempfile.TemporaryDirectory() as tmp:
        job_id = "test-job-123"
        data = {"jobId": job_id, "currentStage": "embed", "stageProgress": {"extract": {"status": "completed"}}}
        path = save_checkpoint(job_id, data, tmp)
        assert os.path.exists(path)
        assert path.endswith(f"{job_id}.json")
        loaded = load_checkpoint(job_id, tmp)
        assert loaded is not None
        assert loaded["currentStage"] == "embed"
        assert loaded["stageProgress"]["extract"]["status"] == "completed"


def test_checkpoint_load_missing_returns_none():
    with tempfile.TemporaryDirectory() as tmp:
        loaded = load_checkpoint("nonexistent-job", tmp)
        assert loaded is None


def test_artifacts_dir_created():
    with tempfile.TemporaryDirectory() as tmp:
        d = artifacts_dir("job-1", tmp)
        assert os.path.isdir(d)
        assert "job-1" in d
        assert "artifacts" in d


def test_compute_modes():
    assert "fast" in COMPUTE_MODES
    assert "balanced" in COMPUTE_MODES
    assert "deep" in COMPUTE_MODES
    cfg = get_pipeline_config("fast")
    assert cfg["chunk_size"] == 800
    assert cfg["overlap"] == 60
    cfg = get_pipeline_config("unknown")
    assert cfg["chunk_size"] == 800  # fallback to fast
