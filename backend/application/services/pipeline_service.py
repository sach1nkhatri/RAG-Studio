"""
Pipeline orchestration service - application layer.
Coordinates pipeline execution and event emission.
"""
import logging
from typing import Callable, Optional, Dict, Any
from domain.entities import IngestionJob, Document
from infrastructure.pipeline.runner import PipelineRunner
from infrastructure.pipeline.event_emitter import EventEmitter

logger = logging.getLogger(__name__)


class PipelineService:
    """Service for orchestrating document ingestion pipelines."""
    
    def __init__(
        self,
        pipeline_runner: PipelineRunner,
        event_emitter: EventEmitter,
    ):
        self.pipeline_runner = pipeline_runner
        self.event_emitter = event_emitter
    
    def start_pipeline(
        self,
        job: IngestionJob,
        document: Document,
        upload_path: str,
        update_job_callback: Callable[[str, Dict[str, Any]], None],
        update_document_callback: Callable[[str, Dict[str, Any]], None],
        update_bot_callback: Optional[Callable[[str, str], None]] = None,
    ) -> None:
        """
        Start ingestion pipeline for a job.
        
        Args:
            job: Ingestion job entity
            document: Document entity
            upload_path: Path to uploaded file
            update_job_callback: Function to update job status
            update_document_callback: Function to update document status
            update_bot_callback: Optional function to update bot index path
        """
        logger.info(
            "Starting pipeline: jobId=%s, botId=%s, documentId=%s, computeMode=%s",
            job.job_id, job.bot_id, document.id, job.compute_mode
        )
        
        # Create event emitter for this job
        emitter = self.event_emitter.create_for_job(job.job_id, job.bot_id)
        
        # Emit initial event
        emitter.emit_stage_start("extract", {"message": "Pipeline started"})
        
        try:
            # Run pipeline
            self.pipeline_runner.run(
                job=job,
                document=document,
                upload_path=upload_path,
                emit=emitter.emit_stage_progress,
                update_job=update_job_callback,
                update_document=update_document_callback,
                update_bot_index=update_bot_callback,
            )
            
            # Emit completion
            emitter.emit_stage_complete("finalize", {"message": "Pipeline completed successfully"})
            
        except Exception as e:
            logger.error("Pipeline failed: %s", e, exc_info=True)
            emitter.emit_stage_failed("pipeline", {"message": str(e), "error": str(e)})
            raise
