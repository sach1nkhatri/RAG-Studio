"""
Domain entities - core business objects.
"""
from dataclasses import dataclass
from typing import Optional, Dict, Any
from datetime import datetime


@dataclass
class Document:
    """Document entity."""
    id: str
    bot_id: str
    name: str
    status: str = "processing"
    chunks: int = 0
    index_path: Optional[str] = None
    error: Optional[str] = None
    meta: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.meta is None:
            self.meta = {}


@dataclass
class IngestionJob:
    """Ingestion job entity."""
    job_id: str
    bot_id: str
    document_id: str
    filename: str
    file_type: str
    file_size: int
    compute_mode: str
    status: str = "queued"
    current_stage: str = "extract"
    stage_progress: Dict[str, Any] = None
    artifacts: Dict[str, str] = None
    metrics: Dict[str, Any] = None
    error: Optional[str] = None
    
    def __post_init__(self):
        if self.stage_progress is None:
            self.stage_progress = {}
        if self.artifacts is None:
            self.artifacts = {}
        if self.metrics is None:
            self.metrics = {}


@dataclass
class Bot:
    """Bot entity."""
    id: str
    user_id: str
    name: str
    faiss_index_path: Optional[str] = None
    system_prompt: Optional[str] = None
    tone: Optional[str] = None
    rules: Optional[str] = None
