"""
Event emitter for pipeline progress - infrastructure layer.
Handles Socket.IO event emission in correct format.
"""
import logging
from typing import Dict, Any, Optional
from flask_socketio import SocketIO

logger = logging.getLogger(__name__)


class EventEmitter:
    """Emits pipeline progress events via Socket.IO."""
    
    def __init__(self, socketio: SocketIO):
        self.socketio = socketio
    
    def create_for_job(self, job_id: str, bot_id: str) -> "JobEventEmitter":
        """Create a job-specific event emitter."""
        return JobEventEmitter(self.socketio, job_id, bot_id)


class JobEventEmitter:
    """Event emitter for a specific ingestion job."""
    
    def __init__(self, socketio: SocketIO, job_id: str, bot_id: str):
        self.socketio = socketio
        self.job_id = job_id
        self.bot_id = bot_id
    
    def emit_stage_progress(self, stage_name: str, payload: Dict[str, Any]) -> None:
        """
        Emit stage progress event. This is the format expected by frontend.
        
        Args:
            stage_name: Stage name (extract, clean, chunk, embed, index, etc.)
            payload: Additional payload data
        """
        data = {
            "jobId": self.job_id,
            "botId": self.bot_id,
            "status": payload.get("status", "running"),
            "currentStage": stage_name,
            "message": payload.get("message", f"{stage_name} in progress"),
            "stageProgress": payload.get("stageProgress", {}),
            **payload
        }
        
        # Emit both events for backward compatibility
        self.socketio.emit("ingest_progress", data)
        self.socketio.emit("vectorize_progress", {
            "jobId": self.job_id,
            "status": stage_name,
            "payload": payload
        })
        
        logger.debug("Emitted progress: stage=%s, jobId=%s", stage_name, self.job_id)
    
    def emit_stage_start(self, stage_name: str, payload: Optional[Dict[str, Any]] = None) -> None:
        """Emit stage start event."""
        self.emit_stage_progress(stage_name, {
            "status": "running",
            "message": f"Starting {stage_name}...",
            **(payload or {})
        })
    
    def emit_stage_complete(self, stage_name: str, payload: Optional[Dict[str, Any]] = None) -> None:
        """Emit stage completion event."""
        self.emit_stage_progress(stage_name, {
            "status": "completed",
            "message": f"{stage_name} completed successfully",
            **(payload or {})
        })
    
    def emit_stage_failed(self, stage_name: str, payload: Optional[Dict[str, Any]] = None) -> None:
        """Emit stage failure event."""
        self.emit_stage_progress(stage_name, {
            "status": "failed",
            "message": payload.get("message", f"{stage_name} failed") if payload else f"{stage_name} failed",
            **(payload or {})
        })
