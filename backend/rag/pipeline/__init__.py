"""
Resumable ingestion pipeline: extract -> clean -> chunk -> embed -> index -> (summarize -> topics ->) finalize.
"""

from .config import COMPUTE_MODES, get_pipeline_config
from .checkpoint import load_checkpoint, save_checkpoint
from .retry import with_retry
from .stages import STAGES, run_stage
from .runner import run_pipeline

__all__ = [
    "COMPUTE_MODES",
    "get_pipeline_config",
    "load_checkpoint",
    "save_checkpoint",
    "with_retry",
    "STAGES",
    "run_stage",
    "run_pipeline",
]
