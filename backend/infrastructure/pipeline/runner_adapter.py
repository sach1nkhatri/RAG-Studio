"""
Pipeline runner adapter - infrastructure layer.
Adapts the existing rag.pipeline.runner to work with clean architecture.
"""
import logging
from typing import Callable, Optional
from rag.pipeline.runner import run_pipeline_in_background
from config.settings import BACKEND_ROOT, INDEXES_DIR, LM_STUDIO_URL, LM_STUDIO_CHAT_MODEL

logger = logging.getLogger(__name__)


class PipelineRunnerAdapter:
    """Adapter for the existing pipeline runner."""
    
    def __init__(self, embedder, base_path: str = None, index_dir: str = None):
        self.embedder = embedder
        self.base_path = base_path or str(BACKEND_ROOT)
        self.index_dir = index_dir or str(INDEXES_DIR)
    
    def run_in_background(
        self,
        job_id: str,
        bot_id: str,
        document_id: str,
        upload_path: str,
        compute_mode: str,
        existing_index_path: Optional[str],
        emit: Callable[[str, dict], None],
        update_document: Callable[..., None],
        update_bot_index: Callable[[str, str], None],
        update_job: Callable[..., None],
        get_job: Callable[[str], Optional[dict]],
        canceled_check: Optional[Callable[[str], bool]] = None,
    ):
        """
        Run pipeline in background thread.
        
        This is a thin adapter around the existing run_pipeline_in_background
        to maintain compatibility while moving toward clean architecture.
        """
        return run_pipeline_in_background(
            job_id=job_id,
            bot_id=bot_id,
            document_id=document_id,
            upload_path=upload_path,
            compute_mode=compute_mode,
            base_path=self.base_path,
            index_dir=self.index_dir,
            embedder=self.embedder,
            existing_index_path=existing_index_path,
            emit=emit,
            update_document=update_document,
            update_bot_index=update_bot_index,
            update_job=update_job,
            get_job=get_job,
            canceled_check=canceled_check,
            lm_studio_url=LM_STUDIO_URL,
            chat_model=LM_STUDIO_CHAT_MODEL,
        )
