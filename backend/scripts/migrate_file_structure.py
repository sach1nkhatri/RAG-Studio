"""
Migration script to reorganize backend file structure.
Moves uploads, pipeline_jobs, faiss_indexes to data/ directory.
"""
import os
import shutil
from pathlib import Path

BACKEND_ROOT = Path(__file__).parent.parent
OLD_UPLOADS = BACKEND_ROOT / "uploads"
OLD_JOBS = BACKEND_ROOT / "pipeline_jobs"
OLD_INDEXES = BACKEND_ROOT / "faiss_indexes"

NEW_DATA = BACKEND_ROOT / "data"
NEW_UPLOADS = NEW_DATA / "uploads"
NEW_JOBS = NEW_DATA / "jobs"
NEW_INDEXES = NEW_DATA / "indexes"

def migrate():
    """Migrate old file structure to new clean structure."""
    print("Starting file structure migration...")
    
    # Create new directories
    NEW_DATA.mkdir(exist_ok=True)
    NEW_UPLOADS.mkdir(exist_ok=True)
    NEW_JOBS.mkdir(exist_ok=True)
    NEW_INDEXES.mkdir(exist_ok=True)
    
    # Move uploads
    if OLD_UPLOADS.exists():
        print(f"Moving uploads from {OLD_UPLOADS} to {NEW_UPLOADS}...")
        for item in OLD_UPLOADS.iterdir():
            dest = NEW_UPLOADS / item.name
            if dest.exists():
                print(f"  Skipping {item.name} (already exists)")
            else:
                shutil.move(str(item), str(dest))
                print(f"  Moved {item.name}")
    
    # Move pipeline_jobs
    if OLD_JOBS.exists():
        print(f"Moving jobs from {OLD_JOBS} to {NEW_JOBS}...")
        for item in OLD_JOBS.iterdir():
            dest = NEW_JOBS / item.name
            if dest.exists():
                print(f"  Skipping {item.name} (already exists)")
            else:
                shutil.move(str(item), str(dest))
                print(f"  Moved {item.name}")
    
    # Move faiss_indexes
    if OLD_INDEXES.exists():
        print(f"Moving indexes from {OLD_INDEXES} to {NEW_INDEXES}...")
        for item in OLD_INDEXES.iterdir():
            dest = NEW_INDEXES / item.name
            if dest.exists():
                print(f"  Skipping {item.name} (already exists)")
            else:
                shutil.move(str(item), str(dest))
                print(f"  Moved {item.name}")
    
    print("Migration complete!")
    print(f"\nNew structure:")
    print(f"  Uploads: {NEW_UPLOADS}")
    print(f"  Jobs: {NEW_JOBS}")
    print(f"  Indexes: {NEW_INDEXES}")

if __name__ == "__main__":
    migrate()
