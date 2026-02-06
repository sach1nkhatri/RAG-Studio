"""
Run pipeline stages sequentially; persist checkpoint after each stage; support resume on retry.
"""

import logging
import threading
import time
from typing import Any, Callable, Dict, Optional

from .checkpoint import artifacts_dir, load_checkpoint, save_checkpoint
from .config import get_pipeline_config
from .stages import STAGE_ORDER, run_stage

logger = logging.getLogger(__name__)


def run_pipeline(
    job_id: str,
    bot_id: str,
    document_id: str,
    upload_path: str,
    compute_mode: str,
    base_path: str,
    index_dir: str,
    embedder,
    existing_index_path: Optional[str],
    emit: Optional[Callable[[str, dict], None]],
    update_document: Callable[..., None],
    update_bot_index: Callable[[str, str], None],
    update_job: Callable[..., None],
    get_job: Callable[[str], Optional[dict]],
    canceled_check: Optional[Callable[[str], bool]] = None,
    lm_studio_url: Optional[str] = None,
    chat_model: Optional[str] = None,
) -> None:
    """
    Run ingestion pipeline. Call from a background thread.
    update_document(document_id, **fields), update_bot_index(bot_id, index_path),
    update_job(job_id, **fields), get_job(job_id) -> job dict or None.
    canceled_check(job_id) -> True if job was canceled.
    """
    started_at = time.time()
    artifacts_path = artifacts_dir(job_id, base_path)
    config = get_pipeline_config(compute_mode)
    
    job_logger = logging.LoggerAdapter(logger, {"jobId": job_id})
    job_logger.info("=" * 80)
    job_logger.info("PIPELINE STARTED: jobId=%s, botId=%s, documentId=%s, computeMode=%s", 
                   job_id, bot_id, document_id, compute_mode)
    job_logger.info("PIPELINE CONFIG: chunk_size=%d, overlap=%d, summarization=%s", 
                   config.get("chunk_size"), config.get("overlap"), config.get("summarization"))
    job_logger.info("ARTIFACTS DIR: %s", artifacts_path)
    job_logger.info("=" * 80)

    ctx = {
        "job_id": job_id,
        "bot_id": bot_id,
        "document_id": document_id,
        "upload_path": upload_path,
        "compute_mode": compute_mode,
        "pipeline_config": config,
        "artifacts_dir": artifacts_path,
        "base_path": base_path,
        "index_dir": index_dir,
        "embedder": embedder,
        "existing_index_path": existing_index_path,
        "emit": emit,
        "update_document": update_document,
        "update_bot_index": update_bot_index,
        "update_job": update_job,
        "started_at": started_at,
        "lm_studio_url": lm_studio_url or "",
        "chat_model": chat_model or "",
    }

    stage_progress = {}
    checkpoint = load_checkpoint(job_id, base_path)
    if checkpoint:
        start_from = checkpoint.get("currentStage") or STAGE_ORDER[0]
        try:
            idx = STAGE_ORDER.index(start_from)
        except ValueError:
            idx = 0
        stages_to_run = STAGE_ORDER[idx:]
        if checkpoint.get("stageProgress"):
            stage_progress = dict(checkpoint["stageProgress"])
    else:
        stages_to_run = STAGE_ORDER
        job_data = get_job(job_id)
        if isinstance(job_data, dict) and job_data.get("stageProgress"):
            stage_progress = dict(job_data["stageProgress"])

    def _save_progress(current_stage: str, stage_progress: dict, status: str = "running"):
        data = {
            "jobId": job_id,
            "currentStage": current_stage,
            "stageProgress": stage_progress,
        }
        try:
            save_checkpoint(job_id, data, base_path)
        except Exception as e:
            logger.warning("Failed to save checkpoint: %s", e)
        try:
            update_job(
                job_id,
                status=status,
                currentStage=current_stage,
                stageProgress=stage_progress,
            )
        except Exception as e:
            logger.warning("Failed to update job in DB: %s", e)

    try:
        update_job(job_id, status="running")
    except Exception as e:
        logger.warning("Failed to set job running: %s", e)

    for stage_name in stages_to_run:
        if canceled_check and canceled_check(job_id):
            job_logger.info("Job canceled at stage %s", stage_name)
            update_job(job_id, status="canceled", currentStage=stage_name)
            return

        stage_start = time.time()
        stage_progress[stage_name] = stage_progress.get(stage_name) or {
            "status": "running",
            "startedAt": stage_start,
            "attempts": 1,
        }
        if isinstance(stage_progress[stage_name], dict):
            stage_progress[stage_name]["status"] = "running"
            stage_progress[stage_name]["attempts"] = stage_progress[stage_name].get("attempts", 0) + 1
            stage_progress[stage_name]["startedAt"] = stage_start

        job_logger.info("-" * 80)
        job_logger.info("STAGE STARTING: %s (attempt %d)", stage_name.upper(), 
                       stage_progress.get(stage_name, {}).get("attempts", 1))
        job_logger.info("-" * 80)
        _save_progress(stage_name, stage_progress, "running")
        if emit:
            # Emit expects (stage_name, payload_dict) format
            emit(stage_name, {
                "status": "running",
                "message": f"Starting {stage_name} stage...",
                "stageProgress": stage_progress,
            })

        try:
            run_stage(stage_name, ctx)
            stage_duration = time.time() - stage_start
            job_logger.info("STAGE COMPLETED: %s ✓ (duration=%.2fs)", stage_name.upper(), stage_duration)
            job_logger.info("-" * 80)
        except Exception as e:
            stage_duration = time.time() - stage_start
            # Summarize and topics are non-blocking - allow pipeline to continue
            non_blocking_stages = {"summarize", "document_guide", "topics"}
            if stage_name in non_blocking_stages:
                job_logger.warning("Stage %s failed (non-blocking): %s (duration=%.2fs)", stage_name, str(e), stage_duration)
                if isinstance(stage_progress.get(stage_name), dict):
                    stage_progress[stage_name]["status"] = "skipped"
                    stage_progress[stage_name]["error"] = str(e)
                    stage_progress[stage_name]["endedAt"] = time.time()
                    stage_progress[stage_name]["durationMs"] = int(stage_duration * 1000)
                _save_progress(stage_name, stage_progress, "running")
                if emit:
                    emit(stage_name, {
                        "status": "skipped",
                        "message": f"{stage_name} skipped: {str(e)[:100]}",
                        "stageProgress": stage_progress,
                    })
                # Continue to next stage
                continue
            else:
                # Critical stages (extract, clean, chunk, embed, index, finalize) - fail pipeline
                job_logger.error("Stage failed: %s (duration=%.2fs, error=%s)", stage_name, stage_duration, str(e))
                if isinstance(stage_progress.get(stage_name), dict):
                    stage_progress[stage_name]["status"] = "failed"
                    stage_progress[stage_name]["error"] = str(e)
                    stage_progress[stage_name]["endedAt"] = time.time()
                    stage_progress[stage_name]["durationMs"] = int(stage_duration * 1000)
                _save_progress(stage_name, stage_progress, "failed")
                update_job(
                    job_id,
                    status="failed",
                    currentStage=stage_name,
                    stageProgress=stage_progress,
                )
                if emit:
                    emit(stage_name, {
                        "status": "failed",
                        "message": str(e),
                        "error": str(e),
                        "stageProgress": stage_progress,
                    })
                update_document(document_id, status="failed", error=str(e))
                return

        if isinstance(stage_progress.get(stage_name), dict):
            stage_progress[stage_name]["status"] = "completed"
            stage_progress[stage_name]["endedAt"] = time.time()
            stage_progress[stage_name]["durationMs"] = int((time.time() - stage_start) * 1000)
        _save_progress(stage_name, stage_progress, "running")
        
        # Emit completion message for each stage
        if emit:
            emit(stage_name, {
                "status": "completed",
                "message": f"{stage_name} completed successfully",
                "stageProgress": stage_progress,
            })

    duration_ms = int((time.time() - started_at) * 1000)
    total_duration = time.time() - started_at
    chunk_count = len(ctx.get("metadatas") or [])
    
    job_logger.info("=" * 80)
    job_logger.info("PIPELINE COMPLETED SUCCESSFULLY ✓")
    job_logger.info("  Duration: %.2f seconds (%.1f minutes)", total_duration, total_duration / 60)
    job_logger.info("  Total chunks indexed: %d", chunk_count)
    job_logger.info("  Index path: %s", ctx.get("index_path", "N/A"))
    job_logger.info("=" * 80)
    
    # Ensure final document update happens (finalize stage should have done this, but ensure it)
    update_document = ctx.get("update_document")
    document_id = ctx.get("document_id")
    if callable(update_document) and document_id:
        try:
            doc_id_str = str(document_id).strip()
            if doc_id_str:
                # Only update if finalize didn't already set it to ready
                # This is a safety net - finalize should have already updated it
                update_document(doc_id_str, status="ready", chunks=chunk_count)
                job_logger.info("Final document update: %s -> ready (%d chunks)", doc_id_str, chunk_count)
            else:
                job_logger.warning("Invalid document_id in final update: %s", document_id)
        except Exception as e:
            job_logger.warning("Final document update failed (non-critical): %s", e)
            # Don't fail - document might already be updated by finalize stage
    
    update_job(
        job_id,
        status="completed",
        currentStage=STAGE_ORDER[-1],
        stageProgress=stage_progress,
        metrics={"durationMs": duration_ms, "chunks": chunk_count},
        artifacts={
            "indexPath": ctx.get("index_path") or "",
            "metaPath": ctx.get("meta_path") or "",
            "summaryPath": ctx.get("summary_path") or "",
            "topicsPath": ctx.get("topics_path") or "",
            "outlinePath": ctx.get("outline_path") or "",
        },
    )
    if emit:
        emit("finalize", {
            "status": "completed",
            "message": f"Pipeline completed successfully ({chunk_count} chunks)",
            "artifacts": ctx.get("index_path"),
            "stageProgress": stage_progress,
        })


def run_pipeline_in_background(*args, **kwargs) -> threading.Thread:
    t = threading.Thread(target=run_pipeline, args=args, kwargs=kwargs, daemon=True)
    t.start()
    return t
