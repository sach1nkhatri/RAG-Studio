"""
Value objects - immutable domain values.
"""
from dataclasses import dataclass
from typing import List, Dict, Any


@dataclass(frozen=True)
class PipelineStage:
    """Pipeline stage value object."""
    name: str
    label: str
    is_critical: bool = True  # Critical stages fail the pipeline if they fail
    
    def __str__(self):
        return self.name


@dataclass(frozen=True)
class Chunk:
    """Text chunk value object."""
    chunk_id: int
    text: str
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            object.__setattr__(self, 'metadata', {})


@dataclass(frozen=True)
class Embedding:
    """Embedding value object."""
    vector: List[float]
    chunk_id: int
    model: str
