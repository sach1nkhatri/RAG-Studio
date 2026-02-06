import json
import logging
import os
import tempfile
import time
import uuid
from functools import partial
from typing import Any, Tuple

import requests
from dotenv import load_dotenv
from flask import Flask, Response, jsonify, request
from flask_cors import CORS
from flask_socketio import SocketIO
from werkzeug.utils import secure_filename

from rag.rag_engine import RAGEngine
from rag.pipeline.runner import run_pipeline_in_background
from utils.health import check_lm_studio_models, check_faiss_permissions, check_disk_space
from utils.model_loader import ensure_models_loaded
from utils.rate_limit import rate_limiter_ingest, rate_limiter_query
from utils.logging_config import setup_structured_logging, get_job_logger
from config.settings import (
    BACKEND_ROOT, UPLOADS_DIR, INDEXES_DIR, JOBS_DIR,
    LM_STUDIO_URL, LM_STUDIO_EMBED_MODEL, LM_STUDIO_CHAT_MODEL,
    DB_SERVICE_URL, DB_SERVICE_KEY, PORT, LOG_LEVEL, MAX_UPLOAD_MB, ALLOWED_EXTENSIONS
)

load_dotenv()

BACKEND_BASE = str(BACKEND_ROOT)
INDEX_DIR = str(INDEXES_DIR)
UPLOAD_DIR = str(UPLOADS_DIR)
PIPELINE_JOBS_DIR = str(JOBS_DIR)

setup_structured_logging(LOG_LEVEL)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024  # From config.settings
CORS(app, supports_credentials=True)
# Use threading mode; polling only to avoid Werkzeug dev server WebSocket errors
socketio = SocketIO(
    app,
    cors_allowed_origins="*",
    async_mode="threading",
    logger=False,
    engineio_logger=False,
    transports=["polling"],
    ping_timeout=60,
    ping_interval=25
)

engine = RAGEngine(LM_STUDIO_URL, INDEX_DIR)

# Auto-load required models on startup
app.logger.info("Checking and loading required LM Studio models...")
try:
    model_status = ensure_models_loaded(
        base_url=LM_STUDIO_URL,
        embed_model=LM_STUDIO_EMBED_MODEL,
        chat_model=LM_STUDIO_CHAT_MODEL,
        load_timeout=300  # Wait up to 5 minutes for models to load
    )
    if model_status["embedModelLoaded"] and model_status["chatModelLoaded"]:
        app.logger.info("✓ All required models loaded successfully")
    else:
        app.logger.warning("⚠ Some models failed to load: %s", model_status)
        if not model_status["embedModelLoaded"]:
            app.logger.warning("  - Embedding model '%s' not loaded", LM_STUDIO_EMBED_MODEL)
        if not model_status["chatModelLoaded"]:
            app.logger.warning("  - Chat model '%s' not loaded", LM_STUDIO_CHAT_MODEL)
except Exception as e:
    app.logger.error("Failed to load models on startup: %s", e)
    app.logger.warning("Backend will continue, but operations may fail until models are loaded manually")


def emit_progress(job_id: str, status: str, payload: dict | None = None):
    payload = payload or {}
    data = {"jobId": job_id, "status": status, "payload": payload}
    socketio.emit("vectorize_progress", data)
    socketio.emit("ingest_progress", {**data, **payload})


def _make_ingest_emit(job_id: str, bot_id: str):
    """
    Callback for pipeline: (stage_name, payload) -> emit ingest_progress + vectorize_progress (alias).
    
    Expected format: emit(stage_name, payload_dict)
    Where stage_name is: extract, clean, chunk, embed, index, summarize, topics, finalize, etc.
    """
    def _emit(stage_name: str, payload: dict | None = None):
        p = payload or {}
        status = p.get("status", "running")
        
        # Map stage names to frontend event statuses for backward compatibility
        stage_to_status = {
            "lm_studio_check": "dependencies_ok",
            "extract": "vectorizing_started",
            "chunk": "chunking",
            "embed": "embedding_progress",
            "index": "faiss_building",
            "finalize": "bot_ready",
        }
        event_status = stage_to_status.get(stage_name, stage_name)
        
        # Preserve the actual status from payload (completed/running/failed)
        # Use mapped status only for legacy compatibility in vectorize_progress
        actual_status = p.get("status", "running")
        
        # Build data object, ensuring status is preserved (not overwritten by **p)
        data = {
            "jobId": job_id,
            "botId": bot_id,
            "currentStage": stage_name,
            "message": p.get("message", f"{stage_name} in progress"),
            "stageProgress": p.get("stageProgress", {}),
            **{k: v for k, v in p.items() if k != "status"},  # Spread payload excluding status
            "status": actual_status,  # Set status last to ensure it's the actual status
        }
        
        # Emit ingest_progress for new format (includes currentStage and actual status)
        socketio.emit("ingest_progress", data)
        
        # Emit vectorize_progress for backward compatibility (uses mapped status)
        socketio.emit("vectorize_progress", {
            "jobId": job_id,
            "status": event_status if actual_status == "completed" else actual_status,
            "payload": p
        })
        
        # Log emission for debugging (especially for clean and finalize stages)
        if stage_name in ("clean", "finalize"):
            app.logger.info("[%s] Emitted event: stage=%s, status=%s, currentStage=%s, message=%s", 
                          job_id, stage_name, actual_status, stage_name, p.get("message", ""))
    return _emit


def _error(message: str, status_code: int = 400, **details) -> Tuple[Any, int]:
    payload = {"error": message}
    if details:
        payload["details"] = details
    app.logger.warning("Error response %d: %s %s", status_code, message, details if details else "")
    return jsonify(payload), status_code


def _allowed_file(filename: str) -> bool:
    _, ext = os.path.splitext(filename.lower())
    return ext in ALLOWED_EXTENSIONS


def _check_dependency(url: str) -> bool:
    try:
        resp = requests.get(url, timeout=3)
        if not resp.ok:
            app.logger.warning("Dependency check %s returned %s", url, resp.status_code)
        return resp.ok
    except requests.RequestException as exc:
        app.logger.warning("Dependency check %s failed: %s", url, exc)
        return False


@app.route("/health", methods=["GET"])
def health():
    deep = request.args.get("deep", "false").lower() == "true"
    status = {"status": "ok"}
    if deep:
        deps = {
            "database": _check_dependency(f"{DB_SERVICE_URL}/health"),
            "lmStudio": _check_dependency(LM_STUDIO_URL),
        }
        models = check_lm_studio_models(LM_STUDIO_URL, LM_STUDIO_EMBED_MODEL, LM_STUDIO_CHAT_MODEL)
        faiss_perms = check_faiss_permissions(INDEX_DIR)
        disk = check_disk_space(INDEX_DIR, min_gb=1.0)
        deps.update(models)
        deps["faissPermissions"] = faiss_perms
        deps["diskSpace"] = disk
        if not all([deps.get("database"), deps.get("lmStudio"), models.get("embedModelLoaded"), faiss_perms.get("writable"), disk.get("sufficient")]):
            status["status"] = "degraded"
        status["dependencies"] = deps
    return jsonify(status)


def _extract_jwt_from_request() -> str | None:
    """Extract JWT token from Authorization header in Flask request."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:]  # Remove "Bearer " prefix
        if token:
            app.logger.debug("Extracted JWT token (length: %d)", len(token))
            return token
    # Don't log warning for health checks or other public endpoints
    if request.path not in ("/health", "/"):
        app.logger.warning("No valid Authorization header found in request to %s", request.path)
    return None


def _get_bot(bot_id: str, jwt_token: str | None = None) -> dict | None:
    """Get bot from database service. Requires JWT for authentication."""
    headers = {}
    if jwt_token:
        headers["Authorization"] = f"Bearer {jwt_token}"
    try:
        resp = requests.get(f"{DB_SERVICE_URL}/bots/{bot_id}", headers=headers, timeout=6)
        if resp.status_code == 200:
            return resp.json()
    except requests.RequestException as exc:
        app.logger.warning("Failed to fetch bot %s: %s", bot_id, exc)
    return None


def _db_service_headers(jwt_token: str | None = None) -> dict:
    """Headers for DB service requests. Uses JWT token if provided, otherwise falls back to X-SERVICE-KEY for backward compatibility."""
    headers = {}
    if jwt_token:
        headers["Authorization"] = f"Bearer {jwt_token}"
    elif DB_SERVICE_KEY:
        # Fallback to service key for backward compatibility
        headers["X-SERVICE-KEY"] = DB_SERVICE_KEY
    return headers


def _create_document_record(bot_id: str, file_name: str, jwt_token: str | None = None) -> str | None:
    payload = {
        "botId": bot_id,
        "name": file_name,
        "status": "processing",
        "chunks": 0,
    }
    headers = _db_service_headers(jwt_token)
    if not jwt_token:
        app.logger.error("Creating document record without JWT token - this will fail!")
    try:
        resp = requests.post(f"{DB_SERVICE_URL}/documents", json=payload, headers=headers, timeout=10)
        if resp.ok:
            record = resp.json()
            # Document model returns 'id' field (transformed from _id)
            doc_id = record.get("id") or record.get("_id")
            if doc_id:
                # Ensure it's a string
                doc_id_str = str(doc_id).strip()
                app.logger.debug("Created document record: %s for bot %s", doc_id_str, bot_id)
                return doc_id_str
            app.logger.warning("Document created but no ID returned: %s", record)
            return None
        # Log why create failed (e.g. 401 auth, 500 DB/Mongo error)
        try:
            err_body = resp.json()
            app.logger.warning(
                "Document create failed: status=%d, response=%s",
                resp.status_code,
                err_body,
            )
        except Exception:
            app.logger.warning(
                "Document create failed: status=%d, body=%s",
                resp.status_code,
                resp.text[:500] if resp.text else "",
            )
    except requests.RequestException as exc:
        app.logger.warning("Document create failed (request error): %s", exc)
    return None


def _get_document_record(doc_id: str, jwt_token: str | None = None) -> dict | None:
    """Get document record from DB service."""
    try:
        doc_id_str = str(doc_id).strip()
        resp = requests.get(f"{DB_SERVICE_URL}/documents/{doc_id_str}", headers=_db_service_headers(jwt_token), timeout=6)
        if resp.status_code == 200:
            return resp.json()
        elif resp.status_code == 404:
            app.logger.warning("Document %s not found in database", doc_id_str)
        elif resp.status_code == 403:
            app.logger.warning("Access denied to document %s (bot ownership check failed)", doc_id_str)
    except requests.RequestException as exc:
        app.logger.warning("Get document %s failed: %s", doc_id, exc)
    return None


def _get_documents_for_bot(bot_id: str, jwt_token: str | None = None) -> list:
    """Get all documents for a bot from DB service. Used for auto prompt generation."""
    try:
        resp = requests.get(
            f"{DB_SERVICE_URL}/documents/bot/{bot_id}",
            headers=_db_service_headers(jwt_token),
            timeout=6,
        )
        if resp.status_code == 200:
            data = resp.json()
            return data if isinstance(data, list) else []
    except requests.RequestException as exc:
        app.logger.warning("Get documents for bot %s failed: %s", bot_id, exc)
    return []


def _build_auto_prompt_from_documents(docs: list, base_prompt: str) -> str:
    """
    Build a document-aware system prompt from uploaded document summaries, topics, and guides.
    Uses document guides (AI-generated at upload) for better retrieval context within token limits.
    Keeps prompt concise to stay under token limits.
    """
    if not docs:
        return base_prompt
    parts = []
    summaries_added = 0
    topics_set = set()
    for doc in docs:
        if doc.get("status") != "ready":
            continue
        meta = doc.get("meta") or {}
        summary = meta.get("docSummary", "")
        guide = meta.get("documentGuide") or {}
        guide_summary = guide.get("globalSummary", "") if isinstance(guide, dict) else ""
        topics = meta.get("topics") or {}
        topic_list = topics.get("topics", []) if isinstance(topics, dict) else []
        keywords = topics.get("keywords", [])[:5] if isinstance(topics, dict) else []  # Reduced from 10
        guide_topics = []
        if isinstance(guide, dict):
            for c in guide.get("chunks", [])[:3]:  # Reduced from 5
                guide_topics.extend(c.get("keyTopics", [])[:2])  # Reduced from 3
        source = guide_summary or summary
        if source:
            # Reduced from 600 to 400 chars per doc to keep prompt shorter
            parts.append(f"- {doc.get('name', 'Document')}: {source[:400]}{'...' if len(source) > 400 else ''}")
            summaries_added += 1
        for t in (topic_list + keywords + guide_topics):
            if isinstance(t, str) and t.strip():
                topics_set.add(t.strip())
    if not parts and not topics_set:
        return base_prompt
    doc_context = "\n".join(parts[:3]) if parts else "Documents attached (see context below)."  # Max 3 docs
    topics_str = ", ".join(sorted(topics_set)[:10]) if topics_set else ""  # Reduced from 20
    auto_prompt = (
        "You are an expert assistant grounded in the uploaded documents. "
        "The following describes what the documents cover:\n\n"
        f"{doc_context}\n\n"
    )
    if topics_str:
        auto_prompt += f"Key topics: {topics_str}.\n\n"
    auto_prompt += (
        "Use ONLY the provided context chunks to answer. Cite the chunk ID [N] for each fact. "
        "If the context doesn't contain enough information, say so clearly."
    )
    if base_prompt.strip():
        # Truncate base_prompt if too long (max 800 chars)
        base_truncated = base_prompt.strip()[:800] + ("..." if len(base_prompt.strip()) > 800 else "")
        auto_prompt = f"{base_truncated}\n\n{auto_prompt}"
    return auto_prompt


def _build_bot_context_prompt(bot_data: dict | None) -> str:
    """
    Build the bot identity/scope header so the LLM knows who it is.
    This goes at the very top of the system prompt.
    Structure: (1) Bot name + scope, (2) Topic rules, (3) Tone/rules, (4) Doc context, (5) Chunks, (6) User question.
    """
    if not bot_data:
        return ""
    name = (bot_data.get("botName") or bot_data.get("name") or "Assistant").strip()
    scope = (bot_data.get("scope") or "").strip()
    system_prompt = (bot_data.get("systemPrompt") or "").strip()
    # Build a clear identity line
    if scope:
        return f"You are {name}. {scope}\n\n"
    if system_prompt:
        # Use first sentence of system prompt as scope if no explicit scope
        first_line = system_prompt.split("\n")[0].strip()[:200]
        return f"You are {name}. {first_line}\n\n"
    return f"You are {name}, an assistant that answers from the provided document context.\n\n"


def _build_topic_enforcement_prompt(bot_data: dict) -> str:
    """
    Build strict topic restriction prompt so the bot refuses off-topic questions.
    Bots created from frontend must not drift from allowed topics.
    """
    allowed = bot_data.get("allowedTopics") or []
    forbidden = bot_data.get("forbiddenTopics") or []
    rules = (bot_data.get("rules") or "").strip()
    parts = []
    if allowed:
        allowed_str = ", ".join([str(t).strip() for t in allowed if str(t).strip()])
        if allowed_str:
            parts.append(
                f"STRICT TOPIC RESTRICTION: You MUST only answer questions about these topics: {allowed_str}. "
                "If the user asks about anything outside these topics, politely refuse: "
                '"I can only help with questions about the allowed topics. Please ask something related to the uploaded documents."'
            )
    if forbidden:
        forbidden_str = ", ".join([str(t).strip() for t in forbidden if str(t).strip()])
        if forbidden_str:
            parts.append(
                f"NEVER answer questions about: {forbidden_str}. "
                "If asked, politely refuse and redirect to allowed topics."
            )
    # Default: stay grounded in documents, refuse off-topic
    if not parts:
        parts.append(
            "TOPIC BOUNDARY: Only answer questions that relate to the uploaded documents. "
            "Refuse general knowledge, off-topic, or unrelated questions. Say: "
            '"I can only answer based on the documents provided. Please ask something related to the uploaded content."'
        )
    if parts:
        return "\n".join(parts) + "\n\n"
    if rules and ("refuse" in rules.lower() or "only" in rules.lower() or "topic" in rules.lower()):
        return f"Rules: {rules}\n\n"
    return ""


def _update_document_record(doc_id: str | None, jwt_token: str | None = None, **fields) -> None:
    if not doc_id:
        app.logger.warning("_update_document_record called with None doc_id")
        return
    try:
        # Ensure doc_id is a string (MongoDB ObjectId might be passed)
        doc_id_str = str(doc_id).strip()
        if not doc_id_str:
            app.logger.warning("_update_document_record called with empty doc_id")
            return
            
        resp = requests.put(f"{DB_SERVICE_URL}/documents/{doc_id_str}", json=fields, headers=_db_service_headers(jwt_token), timeout=10)
        if resp.status_code == 200:
            app.logger.debug("Document %s updated successfully: %s", doc_id_str, list(fields.keys()))
        elif resp.status_code == 404:
            # Try to get more details about why document not found
            try:
                err_body = resp.json()
                app.logger.error("Document %s not found: %s. Fields attempted: %s", doc_id_str, err_body.get("error", "Unknown"), list(fields.keys()))
            except:
                app.logger.error("Document %s not found (404). Check if document exists in database.", doc_id_str)
        elif resp.status_code == 403:
            app.logger.error("Document %s update forbidden (403): Bot ownership check failed. JWT user may not own the bot.", doc_id_str)
        else:
            app.logger.warning("Document update returned status %d: %s", resp.status_code, resp.text[:200])
    except requests.RequestException as exc:
        app.logger.error("Document update failed for %s: %s", doc_id, exc)


def _update_bot_index(bot_id: str, index_path: str, jwt_token: str | None = None) -> None:
    try:
        headers = {}
        if jwt_token:
            headers["Authorization"] = f"Bearer {jwt_token}"
        requests.put(
            f"{DB_SERVICE_URL}/bots/{bot_id}",
            json={"faissIndexPath": index_path},
            headers=headers,
            timeout=10,
        )
    except requests.RequestException as exc:
        app.logger.warning("Bot index update failed: %s", exc)


def _create_ingestion_job(job_id: str, bot_id: str, document_id: str, filename: str, file_type: str, file_size: int, compute_mode: str, jwt_token: str | None = None) -> dict | None:
    payload = {
        "jobId": job_id,
        "botId": bot_id,
        "documentId": document_id,
        "filename": filename,
        "fileType": file_type,
        "fileSize": file_size,
        "computeMode": compute_mode,
        "status": "queued",
        "currentStage": "extract",
        "stageProgress": {},
        "artifacts": {},
        "metrics": {},
    }
    try:
        resp = requests.post(f"{DB_SERVICE_URL}/ingestion-jobs", json=payload, headers=_db_service_headers(jwt_token), timeout=10)
        if resp.ok:
            return resp.json()
    except requests.RequestException as exc:
        app.logger.warning("Create ingestion job failed: %s", exc)
    return None


def _get_ingestion_job(job_id: str, jwt_token: str | None = None) -> dict | None:
    try:
        resp = requests.get(f"{DB_SERVICE_URL}/ingestion-jobs/{job_id}", headers=_db_service_headers(jwt_token), timeout=6)
        if resp.status_code == 200:
            return resp.json()
    except requests.RequestException as exc:
        app.logger.warning("Get ingestion job %s failed: %s", job_id, exc)
    return None


def _update_ingestion_job(job_id: str, jwt_token: str | None = None, **fields) -> None:
    try:
        requests.put(f"{DB_SERVICE_URL}/ingestion-jobs/{job_id}", json=fields, headers=_db_service_headers(jwt_token), timeout=10)
    except requests.RequestException as exc:
        app.logger.warning("Update ingestion job %s failed: %s", job_id, exc)


def _start_ingestion_pipeline(job_id: str, bot_id: str, document_id: str, upload_path: str, compute_mode: str, jwt_token: str | None = None):
    """Start ingestion pipeline with LM Studio validation."""
    app.logger.info("[jobId=%s] Starting ingestion pipeline for bot %s, document %s", job_id, bot_id, document_id)
    
    # Validate LM Studio is available and embedding model is loaded BEFORE starting pipeline
    app.logger.info("[jobId=%s] Checking LM Studio availability...", job_id)
    try:
        model_check = check_lm_studio_models(LM_STUDIO_URL, LM_STUDIO_EMBED_MODEL, LM_STUDIO_CHAT_MODEL)
        if not model_check.get("embedModelLoaded"):
            error_msg = f"Embedding model '{LM_STUDIO_EMBED_MODEL}' is not loaded in LM Studio at {LM_STUDIO_URL}. Please load the model in LM Studio and try again."
            app.logger.error("[jobId=%s] %s", job_id, error_msg)
            _update_document_record(document_id, jwt_token, status="failed", error=error_msg)
            _update_ingestion_job(job_id, jwt_token, status="failed", error=error_msg)
            return
        app.logger.info("[jobId=%s] ✓ LM Studio embedding model '%s' is loaded", job_id, LM_STUDIO_EMBED_MODEL)
    except Exception as e:
        error_msg = f"Cannot connect to LM Studio at {LM_STUDIO_URL}: {str(e)}. Please ensure LM Studio is running."
        app.logger.error("[jobId=%s] %s", job_id, error_msg)
        _update_document_record(document_id, jwt_token, status="failed", error=error_msg)
        _update_ingestion_job(job_id, jwt_token, status="failed", error=error_msg)
        return
    
    # Validate file exists
    if not os.path.exists(upload_path):
        error_msg = f"Upload file not found: {upload_path}"
        app.logger.error("[jobId=%s] %s", job_id, error_msg)
        _update_document_record(document_id, jwt_token, status="failed", error=error_msg)
        _update_ingestion_job(job_id, jwt_token, status="failed", error=error_msg)
        return
    
    app.logger.info("[jobId=%s] ✓ File validated: %s (%d bytes)", job_id, upload_path, os.path.getsize(upload_path))
    
    existing_index = None
    bot_record = _get_bot(bot_id, jwt_token)
    if bot_record:
        existing_index = bot_record.get("faissIndexPath") or None
        if existing_index:
            app.logger.info("[jobId=%s] Found existing index for bot: %s", job_id, existing_index)
    else:
        app.logger.warning("[jobId=%s] Bot %s not found, will create new index", job_id, bot_id)
    
    emit_fn = _make_ingest_emit(job_id, bot_id)
    
    # Emit initial LM Studio check success - this will show "Check LM Studio" as completed
    emit_fn("lm_studio_check", {
        "status": "completed",
        "message": f"LM Studio verified - embedding model '{LM_STUDIO_EMBED_MODEL}' loaded"
    })
    
    # Emit document registration
    emit_fn("document", {
        "status": "completed",
        "message": "Document registered successfully"
    })

    def update_job(jid: str, **fields):
        _update_ingestion_job(jid, jwt_token, **fields)

    def canceled_check(jid: str):
        job = _get_ingestion_job(jid, jwt_token)
        return isinstance(job, dict) and job.get("status") == "canceled"

    # Create closures that capture jwt_token for database updates
    def update_document(doc_id: str | None, **fields):
        _update_document_record(doc_id, jwt_token, **fields)
    
    def update_bot_index(bot_id: str, index_path: str):
        _update_bot_index(bot_id, index_path, jwt_token)

    run_pipeline_in_background(
        job_id=job_id,
        bot_id=bot_id,
        document_id=document_id,
        upload_path=upload_path,
        compute_mode=compute_mode,
        base_path=BACKEND_BASE,
        index_dir=INDEX_DIR,
        embedder=engine.embedder,
        existing_index_path=existing_index,
        emit=emit_fn,
        update_document=update_document,
        update_bot_index=update_bot_index,
        update_job=update_job,
        get_job=lambda jid: _get_ingestion_job(jid, jwt_token),
        canceled_check=canceled_check,
        lm_studio_url=LM_STUDIO_URL,
        chat_model=LM_STUDIO_CHAT_MODEL,
    )


def _get_client_ip() -> str:
    """Get client IP from request."""
    if request.headers.get("X-Forwarded-For"):
        return request.headers.get("X-Forwarded-For").split(",")[0].strip()
    return request.remote_addr or "unknown"


@app.route("/ingest/start", methods=["POST"])
def ingest_start():
    client_ip = _get_client_ip()
    allowed, remaining = rate_limiter_ingest.is_allowed(client_ip)
    if not allowed:
        app.logger.warning("Rate limit exceeded for IP %s on /ingest/start", client_ip)
        return _error(f"Rate limit exceeded. Max 5 requests per minute. Try again later.", 429, retryAfter=60)
    
    # Extract JWT token from request
    jwt_token = _extract_jwt_from_request()
    if not jwt_token:
        return _error("Authentication required. Missing JWT token.", 401)
    
    file = request.files.get("file")
    bot_id = request.form.get("botId")
    compute_mode = (request.form.get("computeMode") or "fast").lower()
    if compute_mode not in ("fast", "balanced", "deep"):
        compute_mode = "fast"
    if not bot_id:
        return _error("Missing botId. Create a bot first.", 400)
    if not file or not file.filename:
        return _error("Missing file upload.", 400)

    filename = secure_filename(file.filename)
    if not _allowed_file(filename):
        return _error(
            f"Unsupported file type for '{filename}'. Allowed extensions: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
            400,
        )

    doc_id = _create_document_record(bot_id, filename, jwt_token)
    if not doc_id:
        return _error("Failed to create document record.", 503)

    job_id = str(uuid.uuid4())
    file_ext = os.path.splitext(filename)[1]
    job_upload_dir = os.path.join(UPLOAD_DIR, job_id)
    os.makedirs(job_upload_dir, exist_ok=True)
    upload_path = os.path.join(job_upload_dir, f"original{file_ext}")
    file.save(upload_path)
    file_size = os.path.getsize(upload_path)

    job_payload = _create_ingestion_job(
        job_id=job_id,
        bot_id=bot_id,
        document_id=doc_id,
        filename=filename,
        file_type=file_ext,
        file_size=file_size,
        compute_mode=compute_mode,
        jwt_token=jwt_token,
    )
    if not job_payload:
        _update_document_record(doc_id, jwt_token, status="failed", error="Failed to create ingestion job.")
        return _error("Failed to create ingestion job.", 503)

    app.logger.info("Ingestion job %s started for bot %s document %s", job_id, bot_id, doc_id)
    _start_ingestion_pipeline(job_id, bot_id, doc_id, upload_path, compute_mode, jwt_token)
    return jsonify({"jobId": job_id, "documentId": doc_id})


@app.route("/ingest/status/<job_id>", methods=["GET"])
def ingest_status(job_id: str):
    jwt_token = _extract_jwt_from_request()
    job = _get_ingestion_job(job_id, jwt_token)
    if not job:
        return _error("Job not found.", 404)
    return jsonify(job)


@app.route("/ingest/retry/<job_id>", methods=["POST"])
def ingest_retry(job_id: str):
    jwt_token = _extract_jwt_from_request()
    if not jwt_token:
        return _error("Authentication required. Missing JWT token.", 401)
    job = _get_ingestion_job(job_id, jwt_token)
    if not job:
        return _error("Job not found.", 404)
    if job.get("status") not in ("failed", "canceled", "paused"):
        return _error("Job cannot be retried in current state.", 400)
    upload_path = None
    job_upload_dir = os.path.join(UPLOAD_DIR, job_id)
    for ext in ALLOWED_EXTENSIONS:
        p = os.path.join(job_upload_dir, f"original{ext}")
        if os.path.exists(p):
            upload_path = p
            break
    if not upload_path:
        return _error("Original file no longer available for retry.", 404)
    _update_ingestion_job(job_id, jwt_token, status="queued")
    _update_document_record(job["documentId"], jwt_token, status="processing", error="")
    app.logger.info("Retrying ingestion job %s", job_id)
    _start_ingestion_pipeline(
        job_id, job["botId"], job["documentId"], upload_path, job.get("computeMode", "fast"), jwt_token
    )
    return jsonify({"jobId": job_id, "message": "Retry started"})


@app.route("/ingest/cancel/<job_id>", methods=["POST"])
def ingest_cancel(job_id: str):
    jwt_token = _extract_jwt_from_request()
    if not jwt_token:
        return _error("Authentication required. Missing JWT token.", 401)
    job = _get_ingestion_job(job_id, jwt_token)
    if not job:
        return _error("Job not found.", 404)
    if job.get("status") in ("completed", "canceled"):
        return _error("Job already finished.", 400)
    _update_ingestion_job(job_id, jwt_token, status="canceled")
    return jsonify({"jobId": job_id, "message": "Cancel requested"})


@app.route("/vectorize", methods=["POST"])
def vectorize():
    """Thin wrapper: same as POST /ingest/start with computeMode=fast. Returns jobId and documentId; use /ingest/status or Socket.IO for progress."""
    # Extract JWT token from request
    jwt_token = _extract_jwt_from_request()
    if not jwt_token:
        return _error("Authentication required. Missing JWT token.", 401)
    
    file = request.files.get("file")
    bot_id = request.form.get("botId")
    if not bot_id:
        app.logger.warning("POST /vectorize: Missing botId")
        return _error("Missing botId. Create a bot first.", 400)
    if not file or not file.filename:
        app.logger.warning("POST /vectorize: Missing file upload (botId=%s)", bot_id)
        return _error("Missing file upload.", 400)

    filename = secure_filename(file.filename)
    if not _allowed_file(filename):
        app.logger.warning("POST /vectorize: Unsupported file type '%s' (botId=%s)", filename, bot_id)
        return _error(
            f"Unsupported file type for '{filename}'. Allowed extensions: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
            400,
        )

    doc_id = _create_document_record(bot_id, filename, jwt_token)
    if not doc_id:
        return _error("Failed to create document record.", 503)

    job_id = str(uuid.uuid4())
    file_ext = os.path.splitext(filename)[1]
    job_upload_dir = os.path.join(UPLOAD_DIR, job_id)
    os.makedirs(job_upload_dir, exist_ok=True)
    upload_path = os.path.join(job_upload_dir, f"original{file_ext}")
    file.save(upload_path)
    file_size = os.path.getsize(upload_path)

    if not _create_ingestion_job(job_id, bot_id, doc_id, filename, file_ext, file_size, "fast", jwt_token):
        _update_document_record(doc_id, jwt_token, status="failed", error="Failed to create ingestion job.")
        return _error("Failed to create ingestion job.", 503)

    emit_progress(job_id, "document_pending", {"documentId": doc_id})
    _start_ingestion_pipeline(job_id, bot_id, doc_id, upload_path, "fast", jwt_token)
    return jsonify({"jobId": job_id, "documentId": doc_id})


def _parse_lm_studio_line(raw_line: bytes) -> str:
    if raw_line.startswith(b"data: "):
        raw_line = raw_line[len(b"data: ") :]
    if raw_line.strip() in (b"[DONE]", b"data: [DONE]"):
        return ""
    try:
        parsed = json.loads(raw_line)
        delta = parsed["choices"][0].get("delta", {}) or parsed["choices"][0].get("message", {})
        return delta.get("content", "")
    except Exception:
        return raw_line.decode("utf-8", errors="ignore")


@app.route("/query", methods=["POST"])
def query():
    client_ip = _get_client_ip()
    allowed, remaining = rate_limiter_query.is_allowed(client_ip)
    if not allowed:
        app.logger.warning("Rate limit exceeded for IP %s on /query", client_ip)
        return _error(f"Rate limit exceeded. Max 30 requests per minute. Try again later.", 429, retryAfter=60)
    
    data = request.json or {}
    question = data.get("query")
    if not question:
        return _error("Missing query.", 400)

    bot_id = data.get("botId")
    index_path = data.get("indexPath")
    # Default system prompt; prefer bot_data from DB when bot_id is provided
    system_prompt = data.get("systemPrompt") or "You are a grounded assistant that only answers from the provided context."
    temperature = float(data.get("temperature", 0.4))
    top_p = float(data.get("top_p", 0.95))
    top_k = int(data.get("top_k", 2))  # Default 2 to stay within 9.5k token context limit
    retrieval_mode = (data.get("retrievalMode") or "").strip().lower()
    if retrieval_mode not in ("basic", "hierarchical"):
        retrieval_mode = None
    section_k = int(data.get("section_k", 3))
    doc_id = data.get("docId", "")

    # Extract JWT token for authentication
    jwt_token = _extract_jwt_from_request()
    if not jwt_token:
        return _error("Authentication required. Missing JWT token.", 401)

    # Always fetch bot when bot_id provided — bot context (name, scope) must reach the LLM
    bot_data = _get_bot(bot_id, jwt_token) if bot_id else None
    if bot_data:
        index_path = bot_data.get("faissIndexPath") or index_path
        # Prefer bot's systemPrompt over request
        system_prompt = bot_data.get("systemPrompt") or system_prompt

    # Build system prompt in order: (1) bot identity/scope, (2) topic rules, (3) tone/rules, (4) doc context, (5) base prompt
    parts = []
    if bot_data:
        bot_context = _build_bot_context_prompt(bot_data)
        if bot_context:
            parts.append(bot_context)
        topic_prompt = _build_topic_enforcement_prompt(bot_data)
        if topic_prompt:
            parts.append(topic_prompt)
        tone = bot_data.get("tone")
        rules = (bot_data.get("rules") or "").strip()
        if tone or rules:
            parts.append(f"Tone: {tone or 'neutral'}.\nRules: {rules}\n\n")

    parts.append(system_prompt.strip())
    system_prompt = "".join(parts)

    # Auto-generate document-aware prompt from uploaded docs (summary + topics)
    if bot_id:
        docs = _get_documents_for_bot(bot_id, jwt_token)
        system_prompt = _build_auto_prompt_from_documents(docs, system_prompt)

    if not index_path:
        return _error("Missing indexPath. Re-upload documents or specify it manually.", 400)

    try:
        # Check LM Studio before querying
        if not _check_dependency(LM_STUDIO_URL):
            return _error(
                f"Cannot connect to LM Studio at {LM_STUDIO_URL}. "
                "Please ensure LM Studio is running and the chat model is loaded.",
                503
            )
        
        result = engine.query(
            index_path=index_path,
            question=question,
            system_prompt=system_prompt,
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
            retrieval_mode=retrieval_mode,
            section_k=section_k,
            doc_id=doc_id,
            max_context_chars=12000,  # ~3k tokens to leave room for system prompt (~1.5k) + question + response buffer
        )
        prompt, sources, stream, retrieval_meta = result
    except ValueError as exc:
        app.logger.warning("Query rejected: %s", exc)
        return _error(str(exc), 400)
    except FileNotFoundError as exc:
        app.logger.warning("Index missing: %s", exc)
        return _error(str(exc), 404)
    except RuntimeError as exc:
        app.logger.error("Query error: %s", exc)
        return _error(str(exc), 503)
    except Exception as exc:
        app.logger.exception("Query failed: %s", exc)
        return _error("Query failed. Check server logs for details.", 500)

    def event_stream():
        meta_payload = {"type": "meta", "sources": sources, "retrievalMode": retrieval_meta.get("retrievalMode", "basic"), "sectionsUsed": retrieval_meta.get("sectionsUsed", []), "chunksUsed": retrieval_meta.get("chunksUsed", 0), "confidence": retrieval_meta.get("confidence", "medium")}
        yield f"data: {json.dumps(meta_payload)}\n\n"
        for line in stream:
            token = _parse_lm_studio_line(line)
            if not token:
                continue
            yield f"data: {json.dumps({'type': 'token', 'text': token})}\n\n"
        yield "data: {\"type\": \"done\"}\n\n"

    headers = {
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    }
    return Response(event_stream(), headers=headers)


@app.route("/documents/<document_id>/artifacts", methods=["GET"])
def get_document_artifacts(document_id: str):
    """Fetch document artifacts (summary, topics, outline, etc.) from stored paths."""
    doc = _get_document_record(document_id)
    if not doc:
        return _error("Document not found.", 404)
    
    meta = doc.get("meta") or {}
    artifacts = {}
    
    # Read summary files
    summary_path = meta.get("summaryPath")
    if summary_path and os.path.exists(summary_path):
        try:
            with open(summary_path, "r", encoding="utf-8", errors="ignore") as f:
                artifacts["docSummary"] = f.read()
        except Exception as e:
            app.logger.warning("Failed to read summary from %s: %s", summary_path, e)
    
    # Read section summaries
    section_summaries_path = meta.get("sectionSummariesPath")
    if section_summaries_path and os.path.exists(section_summaries_path):
        try:
            with open(section_summaries_path, "r", encoding="utf-8", errors="ignore") as f:
                artifacts["sectionSummaries"] = json.load(f)
        except Exception as e:
            app.logger.warning("Failed to read section summaries from %s: %s", section_summaries_path, e)
    
    # Read keypoints
    keypoints_path = meta.get("keypointsPath")
    if keypoints_path and os.path.exists(keypoints_path):
        try:
            with open(keypoints_path, "r", encoding="utf-8", errors="ignore") as f:
                artifacts["keypoints"] = json.load(f)
        except Exception as e:
            app.logger.warning("Failed to read keypoints from %s: %s", keypoints_path, e)
    
    # Topics and outline are already in meta (stored inline)
    if meta.get("topics"):
        artifacts["topics"] = meta["topics"]
    if meta.get("outline"):
        artifacts["outline"] = meta["outline"]
    
    # Include docSummary snippet from meta if available
    if meta.get("docSummary") and not artifacts.get("docSummary"):
        artifacts["docSummary"] = meta["docSummary"]
    
    return jsonify({
        "documentId": document_id,
        "documentName": doc.get("name", ""),
        "computeMode": meta.get("computeMode", "fast"),
        "artifacts": artifacts,
    })


@app.route("/documents/<document_id>/reprocess", methods=["POST"])
def reprocess_document(document_id: str):
    """Reprocess a document with a new compute mode. Finds original file from job history."""
    data = request.json or {}
    compute_mode = (data.get("computeMode") or "fast").lower()
    if compute_mode not in ("fast", "balanced", "deep"):
        compute_mode = "fast"
    
    doc = _get_document_record(document_id)
    if not doc:
        return _error("Document not found.", 404)
    
    bot_id = doc.get("botId")
    if not bot_id:
        return _error("Document has no botId.", 400)
    
    filename = doc.get("name", "")
    if not filename:
        return _error("Document has no filename.", 400)
    
    # Find the original file from the most recent completed job for this document
    original_file = None
    for job_dir_name in os.listdir(UPLOAD_DIR):
        job_upload_path = os.path.join(UPLOAD_DIR, job_dir_name)
        if os.path.isdir(job_upload_path):
            for file_name in os.listdir(job_upload_path):
                if file_name.startswith("original"):
                    file_path = os.path.join(job_upload_path, file_name)
                    job_id = job_dir_name
                    job = _get_ingestion_job(job_id)
                    if job and job.get("documentId") == document_id:
                        original_file = file_path
                        break
            if original_file:
                break
    
    if not original_file:
        return _error(
            "Original file not found. Please re-upload the file to reprocess.",
            404,
            suggestion="Use POST /ingest/start with the same file and a different computeMode.",
        )
    
    # Create a new document record for reprocessing
    new_doc_id = _create_document_record(bot_id, f"{os.path.splitext(filename)[0]}_reprocessed{os.path.splitext(filename)[1]}")
    if not new_doc_id:
        return _error("Failed to create document record for reprocessing.", 503)
    
    # Copy the original file to a new job directory
    job_id = str(uuid.uuid4())
    job_upload_dir = os.path.join(UPLOAD_DIR, job_id)
    os.makedirs(job_upload_dir, exist_ok=True)
    file_ext = os.path.splitext(filename)[1]
    new_upload_path = os.path.join(job_upload_dir, f"original{file_ext}")
    
    try:
        import shutil
        shutil.copy2(original_file, new_upload_path)
        file_size = os.path.getsize(new_upload_path)
    except Exception as e:
        app.logger.error("Failed to copy file for reprocessing: %s", e)
        return _error("Failed to prepare file for reprocessing.", 500)
    
    # Create ingestion job
    job_payload = _create_ingestion_job(
        job_id=job_id,
        bot_id=bot_id,
        document_id=new_doc_id,
        filename=filename,
        file_type=file_ext,
        file_size=file_size,
        compute_mode=compute_mode,
    )
    if not job_payload:
        return _error("Failed to create ingestion job.", 503)
    
    # Start pipeline
    _start_ingestion_pipeline(job_id, bot_id, new_doc_id, new_upload_path, compute_mode)
    
    return jsonify({
        "jobId": job_id,
        "documentId": new_doc_id,
        "computeMode": compute_mode,
        "message": "Reprocessing started",
    })


@app.errorhandler(ValueError)
def handle_value_error(exc: ValueError):
    app.logger.warning("Client error: %s", exc)
    return _error(str(exc), 400)


@app.errorhandler(Exception)
def handle_generic_error(exc: Exception):
    app.logger.exception("Unhandled error: %s", exc)
    return _error("Internal server error", 500)


if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=PORT)
