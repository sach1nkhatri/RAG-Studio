"""
Ingestion job repository implementation - infrastructure layer.
"""
from typing import Optional
from domain.repositories import IngestionJobRepository
from domain.entities import IngestionJob
from infrastructure.database.db_client import DatabaseClient


class IngestionJobRepositoryImpl(IngestionJobRepository):
    """Implementation of IngestionJobRepository using DatabaseClient."""
    
    def __init__(self, db_client: DatabaseClient):
        self.db_client = db_client
    
    def create(
        self,
        job_id: str,
        bot_id: str,
        document_id: str,
        filename: str,
        file_type: str,
        file_size: int,
        compute_mode: str,
        jwt_token: Optional[str] = None
    ) -> Optional[IngestionJob]:
        """Create ingestion job. Returns job entity."""
        data = self.db_client.create_ingestion_job(
            job_id, bot_id, document_id, filename, file_type, file_size, compute_mode, jwt_token
        )
        if not data:
            return None
        return IngestionJob(
            job_id=data.get("jobId", job_id),
            bot_id=data.get("botId", bot_id),
            document_id=data.get("documentId", document_id),
            filename=data.get("filename", filename),
            file_type=data.get("fileType", file_type),
            file_size=data.get("fileSize", file_size),
            compute_mode=data.get("computeMode", compute_mode),
            status=data.get("status", "queued"),
            current_stage=data.get("currentStage", "extract"),
            stage_progress=data.get("stageProgress", {}),
            artifacts=data.get("artifacts", {}),
            metrics=data.get("metrics", {})
        )
    
    def get_by_id(self, job_id: str, jwt_token: Optional[str] = None) -> Optional[IngestionJob]:
        """Get ingestion job by ID."""
        data = self.db_client.get_ingestion_job(job_id, jwt_token)
        if not data:
            return None
        return IngestionJob(
            job_id=data.get("jobId", job_id),
            bot_id=data.get("botId", ""),
            document_id=data.get("documentId", ""),
            filename=data.get("filename", ""),
            file_type=data.get("fileType", ""),
            file_size=data.get("fileSize", 0),
            compute_mode=data.get("computeMode", "fast"),
            status=data.get("status", "queued"),
            current_stage=data.get("currentStage", "extract"),
            stage_progress=data.get("stageProgress", {}),
            artifacts=data.get("artifacts", {}),
            metrics=data.get("metrics", {}),
            error=data.get("error")
        )
    
    def update(self, job_id: str, jwt_token: Optional[str] = None, **fields) -> bool:
        """Update ingestion job fields."""
        return self.db_client.update_ingestion_job(job_id, fields, jwt_token)
