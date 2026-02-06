"""
Application configuration and settings.
Centralized configuration management.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Base paths
BACKEND_ROOT = Path(__file__).parent.parent
DATA_DIR = BACKEND_ROOT / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
INDEXES_DIR = DATA_DIR / "indexes"
JOBS_DIR = DATA_DIR / "jobs"
ARTIFACTS_DIR = DATA_DIR / "artifacts"

# Ensure directories exist
for dir_path in [DATA_DIR, UPLOADS_DIR, INDEXES_DIR, JOBS_DIR, ARTIFACTS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# LM Studio configuration
LM_STUDIO_URL = os.getenv("LM_STUDIO_URL", "http://192.168.1.73:1234")
LM_STUDIO_EMBED_MODEL = os.getenv("LM_STUDIO_EMBED_MODEL", "text-embedding-nomic-embed-text-v1.5")
LM_STUDIO_CHAT_MODEL = os.getenv("LM_STUDIO_CHAT_MODEL", "qwen3-14b")

# Database service configuration
DB_SERVICE_URL = os.getenv("DB_SERVICE_URL", "http://127.0.0.1:4000")
DB_SERVICE_KEY = (os.getenv("DB_SERVICE_KEY", "") or "").strip()

# Flask configuration
PORT = int(os.getenv("PORT", "5001"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "25"))
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md", ".rtf", ".csv", ".json"}

# Pipeline configuration
DEFAULT_COMPUTE_MODE = "balanced"  # Better RAG quality by default

# Chunking configuration (optional overrides - if not set, uses compute mode defaults)
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "0"))  # 0 = use compute mode default
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "0"))  # 0 = use compute mode default
CHUNK_STRATEGY = os.getenv("CHUNK_STRATEGY", "semantic").lower()  # "semantic" or "simple"
