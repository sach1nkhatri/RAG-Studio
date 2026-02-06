"""
Compute mode mapping for pipeline stages.
fast: minimal chunking, index only.
balanced: medium chunking, section-level summarization (Phase 2).
deep: fine chunking, full summarization + topics + outline (Phase 2).
"""
import os

COMPUTE_MODES = {
    "fast": {
        "chunk_size": 800,
        "overlap": 60,
        "top_k": 5,
        "summarization": "doc_only",
        "topics_enabled": False,
        "outline_enabled": False,
        "document_guide_enabled": False,
    },
    "balanced": {
        "chunk_size": 650,
        "overlap": 80,
        "top_k": 5,
        "summarization": "doc_and_section",
        "topics_enabled": True,
        "outline_enabled": False,
        "document_guide_enabled": True,
    },
    "deep": {
        "chunk_size": 450,
        "overlap": 120,
        "top_k": 5,
        "summarization": "doc_section_chunk",
        "topics_enabled": True,
        "outline_enabled": True,
        "document_guide_enabled": True,
    },
}


def get_pipeline_config(compute_mode: str) -> dict:
    """
    Get pipeline configuration for a compute mode.
    Overrides chunk_size and overlap from .env if set.
    """
    mode = compute_mode if compute_mode in COMPUTE_MODES else "fast"
    config = COMPUTE_MODES[mode].copy()
    
    # Override chunk_size from .env if set (non-zero)
    env_chunk_size = int(os.getenv("CHUNK_SIZE", "0"))
    if env_chunk_size > 0:
        config["chunk_size"] = env_chunk_size
    
    # Override overlap from .env if set (non-zero)
    env_overlap = int(os.getenv("CHUNK_OVERLAP", "0"))
    if env_overlap > 0:
        config["overlap"] = env_overlap
    
    # Override chunk strategy from .env if set
    env_strategy = os.getenv("CHUNK_STRATEGY", "").lower()
    if env_strategy in ("semantic", "simple"):
        config["chunk_strategy"] = env_strategy
    else:
        config["chunk_strategy"] = "semantic"  # Default
    
    return config
