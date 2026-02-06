"""
File system manager - infrastructure layer.
Handles file operations and directory management.
"""
import os
import shutil
import logging
from pathlib import Path
from typing import Optional
from config.settings import UPLOADS_DIR, INDEXES_DIR, JOBS_DIR

logger = logging.getLogger(__name__)


class FileManager:
    """Manages file system operations for the application."""
    
    def __init__(
        self,
        uploads_dir: Path = None,
        indexes_dir: Path = None,
        jobs_dir: Path = None
    ):
        self.uploads_dir = Path(uploads_dir) if uploads_dir else UPLOADS_DIR
        self.indexes_dir = Path(indexes_dir) if indexes_dir else INDEXES_DIR
        self.jobs_dir = Path(jobs_dir) if jobs_dir else JOBS_DIR
        
        # Ensure directories exist
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.indexes_dir.mkdir(parents=True, exist_ok=True)
        self.jobs_dir.mkdir(parents=True, exist_ok=True)
    
    def get_upload_path(self, job_id: str, filename: str) -> Path:
        """Get path for uploaded file."""
        job_dir = self.uploads_dir / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        _, ext = os.path.splitext(filename)
        return job_dir / f"original{ext}"
    
    def save_upload(self, file_content, job_id: str, filename: str) -> Path:
        """Save uploaded file. Returns path to saved file."""
        upload_path = self.get_upload_path(job_id, filename)
        upload_path.parent.mkdir(parents=True, exist_ok=True)
        
        if hasattr(file_content, 'save'):  # Flask FileStorage
            file_content.save(str(upload_path))
        elif isinstance(file_content, bytes):
            upload_path.write_bytes(file_content)
        else:
            upload_path.write_text(str(file_content), encoding='utf-8')
        
        return upload_path
    
    def get_index_path(self, bot_id: str, timestamp: Optional[int] = None) -> Path:
        """Get path for FAISS index file."""
        if timestamp is None:
            import time
            timestamp = int(time.time())
        return self.indexes_dir / f"{bot_id}_{timestamp}.index"
    
    def file_exists(self, path: Path) -> bool:
        """Check if file exists."""
        return path.exists() and path.is_file()
    
    def directory_exists(self, path: Path) -> bool:
        """Check if directory exists."""
        return path.exists() and path.is_dir()
    
    def get_file_size(self, path: Path) -> int:
        """Get file size in bytes."""
        return path.stat().st_size if path.exists() else 0
    
    def delete_file(self, path: Path) -> bool:
        """Delete a file. Returns True if successful."""
        try:
            if path.exists():
                path.unlink()
                return True
        except Exception as e:
            logger.warning("Failed to delete file %s: %s", path, e)
        return False
    
    def delete_directory(self, path: Path) -> bool:
        """Delete a directory and all contents. Returns True if successful."""
        try:
            if path.exists() and path.is_dir():
                shutil.rmtree(path)
                return True
        except Exception as e:
            logger.warning("Failed to delete directory %s: %s", path, e)
        return False
