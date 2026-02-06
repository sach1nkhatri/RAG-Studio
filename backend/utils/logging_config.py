"""
Structured logging with jobId context and stage timings.
"""
import logging
import sys
from typing import Optional

logger = logging.getLogger(__name__)


class JobContextFilter(logging.Filter):
    """Add jobId to log records if available in context."""

    def filter(self, record):
        job_id = getattr(record, "jobId", None)
        if job_id:
            record.jobId = job_id
        else:
            record.jobId = "-"
        return True


def setup_structured_logging(level: str = "INFO"):
    """Configure structured logging with jobId context."""
    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] [jobId=%(jobId)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)
    handler.addFilter(JobContextFilter())

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    root_logger.handlers = [handler]

    return root_logger


def get_job_logger(job_id: Optional[str] = None) -> logging.Logger:
    """Get a logger with jobId context."""
    logger_instance = logging.getLogger("rag.pipeline")
    if job_id:
        extra = {"jobId": job_id}
        adapter = logging.LoggerAdapter(logger_instance, extra)
        return adapter
    return logger_instance
