"""
Pipeline stages: each stage (ctx) -> ctx with idempotency via existing artifacts.
"""

import json
import logging
import os
import re
import time
from typing import Any, Callable, Dict, List

import numpy as np

from rag.extractor import extract_text
from rag.chunker import chunk_text
from rag.vectorstore import (
    build_faiss_index,
    load_index,
    load_metadata,
    save_index,
    save_metadata,
)

logger = logging.getLogger(__name__)

EXTRACT = "extract"
CLEAN = "clean"
CHUNK = "chunk"
EMBED = "embed"
INDEX = "index"
SUMMARIZE = "summarize"
DOCUMENT_GUIDE = "document_guide"
TOPICS = "topics"
FINALIZE = "finalize"

STAGE_ORDER = [EXTRACT, CLEAN, CHUNK, EMBED, INDEX, SUMMARIZE, DOCUMENT_GUIDE, TOPICS, FINALIZE]


def _emit(ctx: dict, message: str, payload: dict | None = None) -> None:
    """Emit progress update. The emit function from app.py expects (stage_name, payload_dict)."""
    emit = ctx.get("emit")
    if callable(emit):
        # The emit function from app.py (_make_ingest_emit) expects:
        # emit(stage_name, payload_dict)
        # It will format it as ingest_progress event automatically
        emit(message, payload or {})


def stage_extract(ctx: dict) -> dict:
    """Extract text from uploaded file. Validates file exists and extracts readable content."""
    job_id = ctx["job_id"]
    artifacts_dir = ctx["artifacts_dir"]
    upload_path = ctx.get("upload_path")
    
    job_logger = logging.LoggerAdapter(logger, {"jobId": job_id})
    
    # Validate upload path
    if not upload_path:
        raise ValueError(f"[{job_id}] EXTRACT FAILED: No upload path provided in context")
    if not os.path.exists(upload_path):
        raise FileNotFoundError(f"[{job_id}] EXTRACT FAILED: Upload file not found at {upload_path}")
    
    file_size = os.path.getsize(upload_path)
    job_logger.info("EXTRACT: Starting text extraction from %s (%d bytes)", upload_path, file_size)
    
    out_path = os.path.join(artifacts_dir, "extracted_text.txt")
    if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
        job_logger.info("EXTRACT: Reusing existing extracted text from %s", out_path)
        with open(out_path, "r", encoding="utf-8", errors="ignore") as f:
            ctx["extracted_text"] = f.read()
        ctx["extracted_text_path"] = out_path
        job_logger.info("EXTRACT: ✓ Completed (reused, %d chars)", len(ctx["extracted_text"]))
        return ctx

    _emit(ctx, "extract", {"status": "running", "message": f"Extracting text from {os.path.basename(upload_path)}..."})
    
    try:
        raw = extract_text(upload_path)
        if not raw or not raw.strip():
            raise ValueError(f"[{job_id}] EXTRACT FAILED: No text extracted from file. File may be empty or corrupted.")
        
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(raw)
        ctx["extracted_text_path"] = out_path
        ctx["extracted_text"] = raw
        
        char_count = len(raw)
        job_logger.info("EXTRACT: ✓ Completed successfully - extracted %d characters from %s", char_count, os.path.basename(upload_path))
        _emit(ctx, "extract", {"status": "completed", "message": f"✓ Text extraction completed ({char_count:,} characters)"})
        return ctx
    except ValueError as e:
        job_logger.error("EXTRACT FAILED: %s", str(e))
        raise
    except Exception as e:
        job_logger.error("EXTRACT FAILED: Unexpected error extracting text: %s", str(e))
        raise RuntimeError(f"[{job_id}] EXTRACT FAILED: {str(e)}") from e


def stage_clean(ctx: dict) -> dict:
    job_id = ctx["job_id"]
    artifacts_dir = ctx["artifacts_dir"]
    in_path = ctx.get("extracted_text_path")
    text = ctx.get("extracted_text")
    if not text and in_path and os.path.exists(in_path):
        with open(in_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()

    job_logger = logging.LoggerAdapter(logger, {"jobId": job_id})
    job_logger.info("CLEAN: Starting text cleaning...")
    
    out_path = os.path.join(artifacts_dir, "cleaned_text.txt")
    if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
        job_logger.info("CLEAN: Reusing existing cleaned text from %s", out_path)
        with open(out_path, "r", encoding="utf-8", errors="ignore") as f:
            cleaned_text = f.read()
        ctx["cleaned_text"] = cleaned_text
        ctx["cleaned_text_path"] = out_path
        job_logger.info("CLEAN: ✓ Completed (reused, %d chars)", len(cleaned_text))
        _emit(ctx, "clean", {"status": "completed", "message": f"✓ Text cleaning completed (reused, {len(cleaned_text):,} characters)"})
        return ctx

    if not text:
        raise ValueError(f"[{job_id}] CLEAN FAILED: No extracted text available. Extract stage must complete first.")

    _emit(ctx, "clean", {"status": "running", "message": "Cleaning and normalizing text..."})
    
    try:
        # Normalize whitespace: multiple spaces to single space
        cleaned = re.sub(r"\s+", " ", text).strip()
        # Normalize line breaks: multiple newlines to double newline
        cleaned = re.sub(r"\n\s*\n+", "\n\n", cleaned).strip()
        
        if not cleaned:
            raise ValueError(f"[{job_id}] CLEAN FAILED: Text became empty after cleaning")
        
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(cleaned)
        ctx["cleaned_text_path"] = out_path
        ctx["cleaned_text"] = cleaned
        
        job_logger.info("CLEAN: ✓ Completed successfully - cleaned %d characters", len(cleaned))
        _emit(ctx, "clean", {"status": "completed", "message": f"✓ Text cleaning completed ({len(cleaned):,} characters)"})
        return ctx
    except Exception as e:
        job_logger.error("CLEAN FAILED: %s", str(e))
        raise RuntimeError(f"[{job_id}] CLEAN FAILED: {str(e)}") from e


def stage_chunk(ctx: dict) -> dict:
    """Chunk cleaned text into semantic chunks for embedding. Uses configurable chunk size and overlap."""
    job_id = ctx["job_id"]
    artifacts_dir = ctx["artifacts_dir"]
    config = ctx.get("pipeline_config") or {}
    chunk_size = config.get("chunk_size", 700)
    overlap = config.get("overlap", 80)
    chunk_strategy = config.get("chunk_strategy", "semantic")  # "semantic" or "simple"

    job_logger = logging.LoggerAdapter(logger, {"jobId": job_id})
    job_logger.info("CHUNK: Starting chunking (chunk_size=%d, overlap=%d, strategy=%s)...", 
                   chunk_size, overlap, chunk_strategy)

    text = ctx.get("cleaned_text")
    if not text:
        in_path = ctx.get("cleaned_text_path")
        if in_path and os.path.exists(in_path):
            with open(in_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
    if not text:
        raise ValueError(f"[{job_id}] CHUNK FAILED: No cleaned text available. Clean stage must complete first.")

    out_path = os.path.join(artifacts_dir, "chunks.jsonl")
    if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
        job_logger.info("CHUNK: Reusing existing chunks from %s", out_path)
        chunks = []
        with open(out_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    chunks.append(json.loads(line))
        ctx["chunks"] = chunks
        ctx["chunks_path"] = out_path
        job_logger.info("CHUNK: ✓ Completed (reused, %d chunks)", len(chunks))
        return ctx

    _emit(ctx, "chunk", {"status": "running", "message": f"Chunking document (size={chunk_size}, overlap={overlap}, strategy={chunk_strategy})...", "total": 0})
    
    try:
        # Use semantic chunking by default, fallback to simple if strategy is "simple"
        if chunk_strategy == "simple":
            # Force simple word-based chunking (skip semantic)
            words = text.split()
            raw_chunks = []
            start = 0
            while start < len(words):
                end = min(len(words), start + chunk_size)
                chunk_words = words[start:end]
                raw_chunks.append(" ".join(chunk_words))
                if end == len(words):
                    break
                start = end - overlap
        else:
            # Use semantic chunking (default)
            raw_chunks = [c for c in chunk_text(text, chunk_size=chunk_size, overlap=overlap, strategy=chunk_strategy) if c.strip()]
        if not raw_chunks:
            raise ValueError(f"[{job_id}] CHUNK FAILED: No textual content found after chunking. Text may be too short or contain no words.")

        chunks = [{"chunk_id": i, "text": c} for i, c in enumerate(raw_chunks)]
        with open(out_path, "w", encoding="utf-8") as f:
            for rec in chunks:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        ctx["chunks_path"] = out_path
        ctx["chunks"] = chunks
        
        job_logger.info("CHUNK: ✓ Completed successfully - created %d chunks (avg %d chars/chunk)", 
                       len(chunks), sum(len(c["text"]) for c in chunks) // len(chunks) if chunks else 0)
        _emit(ctx, "chunk", {"status": "completed", "message": f"✓ Chunking completed ({len(chunks)} chunks ready for embedding)", "total": len(chunks), "chunks": len(chunks)})
        return ctx
    except Exception as e:
        job_logger.error("CHUNK FAILED: %s", str(e))
        raise RuntimeError(f"[{job_id}] CHUNK FAILED: {str(e)}") from e


def stage_embed(ctx: dict) -> dict:
    """Generate embeddings for all chunks using LM Studio. Validates LM Studio connection and model availability."""
    job_id = ctx["job_id"]
    artifacts_dir = ctx["artifacts_dir"]
    
    job_logger = logging.LoggerAdapter(logger, {"jobId": job_id})
    job_logger.info("EMBED: Starting embedding generation...")
    
    chunks = ctx.get("chunks") or []
    if not chunks:
        chunks_path = ctx.get("chunks_path")
        if chunks_path and os.path.exists(chunks_path):
            chunks = []
            with open(chunks_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        chunks.append(json.loads(line))
        if not chunks:
            raise ValueError(f"[{job_id}] EMBED FAILED: No chunks available. Chunk stage must complete first.")

    embedder = ctx.get("embedder")
    if not embedder:
        raise RuntimeError(f"[{job_id}] EMBED FAILED: No embedder available in context. Pipeline configuration error.")

    # Validate LM Studio connection BEFORE starting embeddings
    job_logger.info("EMBED: Validating LM Studio connection...")
    try:
        if hasattr(embedder, '_check_connection'):
            if not embedder._check_connection():
                raise RuntimeError(
                    f"[{job_id}] EMBED FAILED: Cannot connect to LM Studio at {embedder.base_url}. "
                    "Please ensure LM Studio is running and the server is started. "
                    "Check the Developer tab in LM Studio."
                )
        job_logger.info("EMBED: ✓ LM Studio connection verified")
    except Exception as e:
        job_logger.error("EMBED FAILED: LM Studio validation error: %s", str(e))
        raise RuntimeError(f"[{job_id}] EMBED FAILED: {str(e)}") from e

    out_path = os.path.join(artifacts_dir, "embeddings.npy")
    if os.path.exists(out_path):
        try:
            arr = np.load(out_path)
            if arr.shape[0] == len(chunks):
                job_logger.info("EMBED: Reusing existing embeddings from %s", out_path)
                ctx["embeddings"] = arr
                ctx["embeddings_path"] = out_path
                job_logger.info("EMBED: ✓ Completed (reused, %d vectors)", len(chunks))
                return ctx
        except Exception as e:
            job_logger.warning("EMBED: Could not reuse existing embeddings: %s", str(e))

    texts = [c["text"] for c in chunks if c.get("text", "").strip()]
    total = len(texts)
    
    if total == 0:
        raise ValueError(f"[{job_id}] EMBED FAILED: No valid text chunks to embed (all chunks are empty)")
    
    job_logger.info("EMBED: Generating embeddings for %d chunks using model '%s'...", total, embedder.model)
    _emit(ctx, "embed", {"status": "running", "message": f"Generating embeddings for {total} chunks...", "current": 0, "total": total})
    
    embeddings = []
    failed_chunks = []
    
    for i, text in enumerate(texts):
        if not text.strip():
            job_logger.warning("EMBED: Skipping empty chunk %d", i)
            continue
        
        try:
            job_logger.debug("EMBED: Embedding chunk %d/%d (length: %d chars)", i + 1, total, len(text))
            vec = embedder.embed_texts([text])[0]
            embeddings.append(vec)
            
            # Emit progress every chunk
            _emit(ctx, "embed", {
                "status": "running",
                "message": f"Embedding chunk {i + 1}/{total}",
                "current": i + 1,
                "total": total,
                "stageProgress": {"embed": {"current": i + 1, "total": total}}
            })
            
            # Log every 5 chunks or on last chunk
            if (i + 1) % 5 == 0 or (i + 1) == total:
                job_logger.info("EMBED: Progress: %d/%d chunks embedded", i + 1, total)
                
        except Exception as e:
            failed_chunks.append(i + 1)
            job_logger.error("EMBED: Failed to embed chunk %d/%d: %s", i + 1, total, str(e))
            # For critical failures, raise immediately
            if "Cannot connect" in str(e) or "model" in str(e).lower():
                raise RuntimeError(
                    f"[{job_id}] EMBED FAILED at chunk {i + 1}/{total}: {str(e)}. "
                    "Please check LM Studio is running and the embedding model is loaded."
                ) from e
    
    if not embeddings:
        raise ValueError(f"[{job_id}] EMBED FAILED: No embeddings produced. All {total} chunks failed to embed.")
    
    if failed_chunks:
        job_logger.warning("EMBED: %d chunks failed, but %d succeeded. Continuing...", len(failed_chunks), len(embeddings))
    
    try:
        arr = np.array(embeddings).astype("float32")
        np.save(out_path, arr)
        ctx["embeddings"] = arr
        ctx["embeddings_path"] = out_path
        ctx["embed_calls"] = len(embeddings)
        
        job_logger.info("EMBED: ✓ Completed successfully - generated %d embeddings (shape: %s)", 
                       len(embeddings), arr.shape)
        _emit(ctx, "embed", {
            "status": "completed",
            "message": f"✓ All embeddings generated successfully ({len(embeddings)}/{total} chunks)",
            "current": total,
            "total": total
        })
        return ctx
    except Exception as e:
        job_logger.error("EMBED FAILED: Error saving embeddings: %s", str(e))
        raise RuntimeError(f"[{job_id}] EMBED FAILED: Could not save embeddings: {str(e)}") from e


def stage_index(ctx: dict) -> dict:
    """Build FAISS vector index from embeddings. Merges with existing index if available."""
    job_id = ctx["job_id"]
    bot_id = ctx["bot_id"]
    index_dir = ctx["index_dir"]
    
    job_logger = logging.LoggerAdapter(logger, {"jobId": job_id})
    job_logger.info("INDEX: Starting FAISS index construction...")
    
    embeddings = ctx.get("embeddings")
    chunks = ctx.get("chunks") or []
    existing_index_path = ctx.get("existing_index_path")

    # Load embeddings if not in context
    if embeddings is None:
        emb_path = ctx.get("embeddings_path")
        if emb_path and os.path.exists(emb_path):
            try:
                embeddings = np.load(emb_path)
                job_logger.info("INDEX: Loaded embeddings from %s (shape: %s)", emb_path, embeddings.shape)
            except Exception as e:
                raise ValueError(f"[{job_id}] INDEX FAILED: Could not load embeddings from {emb_path}: {str(e)}")
        else:
            raise ValueError(f"[{job_id}] INDEX FAILED: No embeddings available. Embed stage must complete first.")
    
    # Validate embeddings
    if embeddings.shape[0] == 0:
        raise ValueError(f"[{job_id}] INDEX FAILED: Embeddings array is empty. No vectors to index.")
    
    # Load chunks if not in context
    if not chunks and ctx.get("chunks_path"):
        try:
            with open(ctx["chunks_path"], "r", encoding="utf-8") as f:
                chunks = [json.loads(line) for line in f if line.strip()]
            job_logger.info("INDEX: Loaded %d chunks from file", len(chunks))
        except Exception as e:
            raise ValueError(f"[{job_id}] INDEX FAILED: Could not load chunks: {str(e)}")

    if not chunks:
        raise ValueError(f"[{job_id}] INDEX FAILED: No chunks available. Chunk stage must complete first.")

    n_new = embeddings.shape[0]
    metadatas_new = [{"chunk_id": c.get("chunk_id", i), "text": c.get("text", "")} for i, c in enumerate(chunks[:n_new])]
    
    # Ensure metadata matches embedding count
    if len(metadatas_new) < n_new:
        job_logger.warning("INDEX: Metadata count (%d) < embedding count (%d), padding...", len(metadatas_new), n_new)
        for i in range(len(metadatas_new), n_new):
            metadatas_new.append({"chunk_id": i, "text": chunks[i]["text"] if i < len(chunks) else ""})

    _emit(ctx, "index", {"status": "running", "message": "Building FAISS vector index..."})
    
    index = None
    combined_meta = metadatas_new
    is_merge = False
    
    # Try to merge with existing index
    if existing_index_path and os.path.exists(existing_index_path):
        try:
            job_logger.info("INDEX: Attempting to merge with existing index: %s", existing_index_path)
            index = load_index(existing_index_path)
            existing_meta = load_metadata(existing_index_path)
            combined_meta = existing_meta + metadatas_new
            index.add(embeddings)
            index_path = existing_index_path
            is_merge = True
            job_logger.info("INDEX: ✓ Merged with existing index (%d existing + %d new = %d total chunks)", 
                          len(existing_meta), len(metadatas_new), len(combined_meta))
            _emit(ctx, "index", {
                "status": "running",
                "message": f"Merging with existing index ({len(existing_meta)} existing + {len(metadatas_new)} new chunks)",
                "existingChunks": len(existing_meta),
                "newChunks": len(metadatas_new)
            })
        except Exception as e:
            job_logger.warning("INDEX: Could not merge with existing index %s: %s. Creating new index.", existing_index_path, str(e))
            index = None

    # Create new index if merge failed or no existing index
    if index is None:
        try:
            job_logger.info("INDEX: Creating new FAISS index for %d vectors...", len(embeddings))
            index = build_faiss_index(embeddings.tolist())
            timestamp = int(time.time())
            index_path = os.path.join(index_dir, f"{bot_id}_{timestamp}.index")
            job_logger.info("INDEX: New index will be saved to: %s", index_path)
        except Exception as e:
            job_logger.error("INDEX FAILED: Could not build FAISS index: %s", str(e))
            raise RuntimeError(f"[{job_id}] INDEX FAILED: FAISS index construction failed: {str(e)}") from e

    # Save index and metadata
    try:
        job_logger.info("INDEX: Saving FAISS index to %s...", index_path)
        save_index(index, index_path)
        save_metadata(index_path, combined_meta)
        meta_path = f"{index_path}.meta.json"
        
        # Verify files were created
        if not os.path.exists(index_path):
            raise RuntimeError(f"Index file was not created: {index_path}")
        if not os.path.exists(meta_path):
            raise RuntimeError(f"Metadata file was not created: {meta_path}")
        
        job_logger.info("INDEX: ✓ Index files saved successfully")
    except Exception as e:
        job_logger.error("INDEX FAILED: Error saving index files: %s", str(e))
        raise RuntimeError(f"[{job_id}] INDEX FAILED: Could not save index: {str(e)}") from e

    ctx["index_path"] = index_path
    ctx["meta_path"] = meta_path
    ctx["metadatas"] = combined_meta
    ctx["artifacts_index_path"] = index_path
    ctx["artifacts_meta_path"] = meta_path
    
    # Update document with chunk count and index path immediately after indexing
    update_document = ctx.get("update_document")
    document_id = ctx.get("document_id")
    if callable(update_document) and document_id:
        try:
            doc_id_str = str(document_id).strip()
            if doc_id_str:
                update_document(doc_id_str, chunks=len(combined_meta), indexPath=index_path, status="processing")
                job_logger.info("INDEX: ✓ Updated document %s with %d chunks, indexPath=%s", 
                              doc_id_str, len(combined_meta), index_path)
            else:
                job_logger.warning("INDEX: Invalid document_id: %s", document_id)
        except Exception as e:
            job_logger.warning("INDEX: Failed to update document (non-critical): %s", str(e))
            # Don't fail pipeline - continue to next stage
    
    action = "merged" if is_merge else "created"
    job_logger.info("INDEX: ✓ Completed successfully - %s index with %d total chunks at %s", 
                   action, len(combined_meta), index_path)
    _emit(ctx, "index", {
        "status": "completed",
        "message": f"✓ FAISS index {action} successfully ({len(combined_meta)} total chunks)",
        "indexPath": index_path,
        "chunks": len(combined_meta),
        "action": action
    })
    return ctx


def stage_summarize(ctx: dict) -> dict:
    """Phase 2: doc/section/keypoint summaries via LM Studio. Respects pipeline_config summarization."""
    job_id = ctx["job_id"]
    artifacts_dir_path = ctx["artifacts_dir"]
    config = ctx.get("pipeline_config") or {}
    mode = config.get("summarization", "doc_only")
    lm_url = ctx.get("lm_studio_url")
    chat_model = ctx.get("chat_model")
    metadatas = ctx.get("metadatas")
    if not metadatas and ctx.get("chunks_path") and os.path.exists(ctx["chunks_path"]):
        with open(ctx["chunks_path"], "r", encoding="utf-8") as f:
            metadatas = [json.loads(ln) for ln in f if ln.strip()]

    if not lm_url or not chat_model:
        logger.info("[%s] summarize: skipped (no LM Studio chat config)", job_id)
        return ctx
    if not metadatas:
        logger.warning("[%s] summarize: no metadatas, skipping", job_id)
        return ctx

    doc_path = os.path.join(artifacts_dir_path, "doc_summary.md")
    section_path = os.path.join(artifacts_dir_path, "section_summaries.json")
    keypoints_path = os.path.join(artifacts_dir_path, "keypoints.json")

    if os.path.exists(doc_path) and os.path.getsize(doc_path) > 0:
        logger.info("[%s] summarize: reusing existing summaries", job_id)
        ctx["summary_path"] = doc_path
        ctx["section_summaries_path"] = section_path if os.path.exists(section_path) else ""
        ctx["keypoints_path"] = keypoints_path if os.path.exists(keypoints_path) else ""
        return ctx

    _emit(ctx, "summarize", {"message": "Generating document summary..."})
    try:
        from .summarize import doc_summary, section_summaries, keypoints as keypoints_fn
        summary_md = doc_summary(lm_url, chat_model, metadatas)
        with open(doc_path, "w", encoding="utf-8") as f:
            f.write(summary_md or "(No summary generated.)")
        ctx["summary_path"] = doc_path
        ctx["doc_summary_text"] = summary_md

        if mode in ("doc_and_section", "doc_section_chunk"):
            try:
                sections = section_summaries(lm_url, chat_model, metadatas)
                with open(section_path, "w", encoding="utf-8") as f:
                    json.dump(sections, f, ensure_ascii=False, indent=2)
                ctx["section_summaries_path"] = section_path
                ctx["section_summaries"] = sections
                index_path = ctx.get("index_path")
                embedder = ctx.get("embedder")
                if index_path and embedder and sections:
                    try:
                        from rag.vectorstore import build_faiss_index, save_index, section_index_path, save_section_meta
                        section_texts = [s.get("summary", "") for s in sections]
                        if section_texts:
                            section_embs = embedder.embed_texts(section_texts)
                            if section_embs:
                                sec_index = build_faiss_index(section_embs)
                                sec_path = section_index_path(index_path)
                                save_index(sec_index, sec_path)
                                section_meta = [{"title": s.get("title", ""), "startChunk": s.get("startChunk", 0), "endChunk": s.get("endChunk", 0)} for s in sections]
                                save_section_meta(index_path, section_meta)
                                logger.info("[%s] summarize: wrote section index %s", job_id, sec_path)
                    except Exception as sec_e:
                        logger.warning("[%s] section index build failed (non-blocking): %s", job_id, sec_e)
            except Exception as sec_err:
                logger.warning("[%s] section summaries failed (non-blocking): %s", job_id, sec_err)
                ctx["section_summaries_path"] = ""

        if mode == "doc_section_chunk":
            try:
                kp = keypoints_fn(lm_url, chat_model, metadatas)
                with open(keypoints_path, "w", encoding="utf-8") as f:
                    json.dump(kp, f, ensure_ascii=False, indent=2)
                ctx["keypoints_path"] = keypoints_path
            except Exception as kp_err:
                logger.warning("[%s] keypoints extraction failed (non-blocking): %s", job_id, kp_err)
                ctx["keypoints_path"] = ""
        else:
            ctx["keypoints_path"] = ""
        logger.info("[%s] summarize: completed successfully", job_id)
        _emit(ctx, "summarize", {"message": "Summary generation completed successfully"})
    except Exception as e:
        # Summarize failures are non-blocking - pipeline continues
        logger.warning("[%s] summarize failed (non-blocking): %s", job_id, e)
        _emit(ctx, "summarize", {"message": f"Summary generation skipped: {str(e)[:100]}"})
        if not os.path.exists(doc_path):
            with open(doc_path, "w", encoding="utf-8") as f:
                f.write("(Summary generation failed - pipeline continued successfully.)")
        ctx["summary_path"] = doc_path
        ctx["section_summaries_path"] = ""
        ctx["keypoints_path"] = ""
        # Don't raise - allow pipeline to continue
    return ctx


def stage_document_guide(ctx: dict) -> dict:
    """
    Generate document guide: analyze ~9k token chunks with LLM to produce retrieval prompts.
    Stored for query-time to stay within LM context limits.
    """
    job_id = ctx["job_id"]
    artifacts_dir_path = ctx["artifacts_dir"]
    config = ctx.get("pipeline_config") or {}
    lm_url = ctx.get("lm_studio_url")
    chat_model = ctx.get("chat_model")
    guide_enabled = config.get("document_guide_enabled", True)

    guide_path = os.path.join(artifacts_dir_path, "document_guide.json")

    if not guide_enabled:
        logger.info("[%s] document_guide: skipped (disabled in config)", job_id)
        ctx["document_guide_path"] = ""
        ctx["document_guide_data"] = {}
        return ctx

    if os.path.exists(guide_path) and os.path.getsize(guide_path) > 0:
        logger.info("[%s] document_guide: reusing existing document_guide.json", job_id)
        with open(guide_path, "r", encoding="utf-8") as f:
            ctx["document_guide_data"] = json.load(f)
        ctx["document_guide_path"] = guide_path
        return ctx

    if not lm_url or not chat_model:
        logger.info("[%s] document_guide: skipped (no LM Studio chat config)", job_id)
        ctx["document_guide_path"] = ""
        ctx["document_guide_data"] = {}
        return ctx

    cleaned = ctx.get("cleaned_text")
    if not cleaned and ctx.get("cleaned_text_path") and os.path.exists(ctx.get("cleaned_text_path", "")):
        with open(ctx["cleaned_text_path"], "r", encoding="utf-8", errors="ignore") as f:
            cleaned = f.read()

    if not cleaned or len(cleaned.strip()) < 500:
        logger.info("[%s] document_guide: skipped (document too short)", job_id)
        ctx["document_guide_path"] = ""
        ctx["document_guide_data"] = {}
        return ctx

    _emit(ctx, "document_guide", {"status": "running", "message": "Generating document guide for retrieval..."})
    try:
        from .document_guide import generate_document_guide

        guide = generate_document_guide(
            base_url=lm_url,
            model=chat_model,
            cleaned_text=cleaned,
            max_tokens=512,
            timeout=90,
        )
        with open(guide_path, "w", encoding="utf-8") as f:
            json.dump(guide, f, ensure_ascii=False, indent=2)
        ctx["document_guide_path"] = guide_path
        ctx["document_guide_data"] = guide
        logger.info("[%s] document_guide: completed (%d chunks analyzed)", job_id, guide.get("totalChunks", 0))
        _emit(ctx, "document_guide", {"status": "completed", "message": f"Document guide generated ({guide.get('totalChunks', 0)} sections)"})
    except Exception as e:
        logger.warning("[%s] document_guide failed (non-blocking): %s", job_id, e)
        ctx["document_guide_path"] = ""
        ctx["document_guide_data"] = {}
        _emit(ctx, "document_guide", {"message": f"Document guide skipped: {str(e)[:80]}"})
    return ctx


def stage_topics(ctx: dict) -> dict:
    """Phase 2: topics/entities/keywords + outline. Respects pipeline_config topics_enabled, outline_enabled."""
    job_id = ctx["job_id"]
    artifacts_dir_path = ctx["artifacts_dir"]
    config = ctx.get("pipeline_config") or {}
    topics_enabled = config.get("topics_enabled", False)
    outline_enabled = config.get("outline_enabled", False)

    topics_path = os.path.join(artifacts_dir_path, "topics.json")
    outline_path = os.path.join(artifacts_dir_path, "outline.json")

    if topics_enabled and os.path.exists(topics_path) and os.path.getsize(topics_path) > 0:
        logger.info("[%s] topics: reusing existing topics.json", job_id)
        with open(topics_path, "r", encoding="utf-8") as f:
            ctx["topics_data"] = json.load(f)
        ctx["topics_path"] = topics_path
    elif topics_enabled:
        _emit(ctx, "topics", {"message": "Extracting topics and keywords..."})
        try:
            from .topics import extract_topics_json
            cleaned = ctx.get("cleaned_text")
            if not cleaned and ctx.get("cleaned_text_path") and os.path.exists(ctx["cleaned_text_path"]):
                with open(ctx["cleaned_text_path"], "r", encoding="utf-8", errors="ignore") as f:
                    cleaned = f.read()
            metadatas = ctx.get("metadatas")
            if not metadatas and ctx.get("chunks_path") and os.path.exists(ctx["chunks_path"]):
                with open(ctx["chunks_path"], "r", encoding="utf-8") as f:
                    metadatas = [json.loads(ln) for ln in f if ln.strip()]
            embeddings = ctx.get("embeddings")
            if embeddings is None and ctx.get("embeddings_path") and os.path.exists(ctx["embeddings_path"]):
                embeddings = np.load(ctx["embeddings_path"])
            data = extract_topics_json(cleaned or "", metadatas or [], embeddings, n_topics=5, n_keywords=25, n_entities=30)
            with open(topics_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            ctx["topics_path"] = topics_path
            ctx["topics_data"] = data
            logger.info("[%s] topics: wrote topics.json", job_id)
        except Exception as e:
            logger.warning("[%s] topics extraction failed: %s", job_id, e)
            ctx["topics_path"] = ""
            ctx["topics_data"] = {}
    else:
        ctx["topics_path"] = ""
        ctx["topics_data"] = {}

    if outline_enabled and os.path.exists(outline_path) and os.path.getsize(outline_path) > 0:
        logger.info("[%s] topics: reusing existing outline.json", job_id)
        with open(outline_path, "r", encoding="utf-8") as f:
            ctx["outline_data"] = json.load(f)
        ctx["outline_path"] = outline_path
    elif outline_enabled:
        _emit(ctx, "outline", {"message": "Building outline..."})
        try:
            from .outline import outline_from_headings, outline_from_clustering
            cleaned = ctx.get("cleaned_text")
            if not cleaned and ctx.get("cleaned_text_path") and os.path.exists(ctx["cleaned_text_path"]):
                with open(ctx["cleaned_text_path"], "r", encoding="utf-8", errors="ignore") as f:
                    cleaned = f.read()
            outline = outline_from_headings(cleaned or "")
            if not outline:
                metadatas = ctx.get("metadatas")
                if not metadatas and ctx.get("chunks_path") and os.path.exists(ctx["chunks_path"]):
                    with open(ctx["chunks_path"], "r", encoding="utf-8") as f:
                        metadatas = [json.loads(ln) for ln in f if ln.strip()]
                embeddings = ctx.get("embeddings")
                if embeddings is None and ctx.get("embeddings_path") and os.path.exists(ctx["embeddings_path"]):
                    embeddings = np.load(ctx["embeddings_path"])
                if metadatas and embeddings is not None:
                    outline = outline_from_clustering(metadatas, embeddings, n_clusters=8)
            with open(outline_path, "w", encoding="utf-8") as f:
                json.dump(outline, f, ensure_ascii=False, indent=2)
            ctx["outline_path"] = outline_path
            ctx["outline_data"] = outline
            logger.info("[%s] outline: wrote outline.json (%s entries)", job_id, len(outline))
        except Exception as e:
            logger.warning("[%s] outline failed: %s", job_id, e)
            ctx["outline_path"] = ""
            ctx["outline_data"] = []
    else:
        ctx["outline_path"] = ""
        ctx["outline_data"] = []

    return ctx


def stage_finalize(ctx: dict) -> dict:
    """Update document and bot in DB; mark job completed. Pass artifact paths and meta for UI."""
    job_id = ctx["job_id"]
    document_id = ctx.get("document_id")
    bot_id = ctx["bot_id"]
    index_path = ctx.get("index_path")
    metadatas = ctx.get("metadatas") or []
    update_document = ctx.get("update_document")
    update_bot_index = ctx.get("update_bot_index")
    update_job = ctx.get("update_job")

    _emit(ctx, "finalize", {"status": "running", "message": "Finalizing..."})
    meta = {}
    if ctx.get("summary_path"):
        meta["summaryPath"] = ctx["summary_path"]
    if ctx.get("doc_summary_text"):
        meta["docSummary"] = (ctx["doc_summary_text"] or "")[:1500]  # Longer summary for auto-prompt
    if ctx.get("section_summaries_path"):
        meta["sectionSummariesPath"] = ctx["section_summaries_path"]
    if ctx.get("keypoints_path"):
        meta["keypointsPath"] = ctx["keypoints_path"]
    if ctx.get("outline_path"):
        meta["outlinePath"] = ctx["outline_path"]
    if ctx.get("topics_path"):
        meta["topicsPath"] = ctx["topics_path"]
    if ctx.get("topics_data"):
        meta["topics"] = ctx["topics_data"]
    if ctx.get("outline_data"):
        meta["outline"] = ctx["outline_data"]
    if ctx.get("document_guide_path"):
        meta["documentGuidePath"] = ctx["document_guide_path"]
    if ctx.get("document_guide_data"):
        meta["documentGuide"] = ctx["document_guide_data"]

    artifacts = {
        "indexPath": index_path or "",
        "metaPath": ctx.get("meta_path") or "",
        "summaryPath": ctx.get("summary_path") or "",
        "topicsPath": ctx.get("topics_path") or "",
        "outlinePath": ctx.get("outline_path") or "",
    }

    if callable(update_document) and document_id:
        chunk_count = len(metadatas)
        try:
            # Ensure document_id is a string
            doc_id_str = str(document_id).strip()
            if not doc_id_str:
                logger.error("[%s] finalize: Invalid document_id: %s", job_id, document_id)
            else:
                update_document(
                    doc_id_str,
                    status="ready",
                    indexPath=index_path,
                    chunks=chunk_count,
                    error=None,
                    meta=meta,
                )
                logger.info("[%s] finalize: Updated document %s with %d chunks, status=ready", job_id, doc_id_str, chunk_count)
                _emit(ctx, "finalize", {"status": "completed", "message": f"Document finalized successfully ({chunk_count} chunks indexed)"})
                _emit(ctx, "bot_ready", {"status": "completed", "message": "✓ Bot is ready to answer questions!", "chunks": chunk_count})
        except Exception as e:
            logger.error("[%s] finalize: Failed to update document %s: %s", job_id, document_id, e)
            # Don't fail pipeline - document might already be updated
            _emit(ctx, "finalize", {"message": f"Document update warning: {str(e)[:100]}"})
    if callable(update_bot_index) and index_path:
        try:
            update_bot_index(bot_id, index_path)
            logger.info("[%s] finalize: Updated bot %s with index path", job_id, bot_id)
        except Exception as e:
            logger.warning("[%s] finalize: Failed to update bot index: %s", job_id, e)
    
    if callable(update_job):
        try:
            update_job(
                job_id,
                status="completed",
                currentStage=FINALIZE,
                artifacts=artifacts,
                metrics={
                    "chunks": len(metadatas),
                    "durationMs": int((time.time() - ctx.get("started_at", time.time())) * 1000),
                },
            )
            logger.info("[%s] finalize: Updated job status to completed", job_id)
        except Exception as e:
            logger.warning("[%s] finalize: Failed to update job: %s", job_id, e)
    
    _emit(ctx, "finalize", {"status": "completed", "message": "Pipeline completed successfully!"})
    logger.info("[%s] finalize: completed successfully", job_id)
    return ctx


STAGES: Dict[str, Callable[[dict], dict]] = {
    EXTRACT: stage_extract,
    CLEAN: stage_clean,
    CHUNK: stage_chunk,
    EMBED: stage_embed,
    INDEX: stage_index,
    SUMMARIZE: stage_summarize,
    DOCUMENT_GUIDE: stage_document_guide,
    TOPICS: stage_topics,
    FINALIZE: stage_finalize,
}


def run_stage(stage_name: str, ctx: dict) -> dict:
    if stage_name not in STAGES:
        raise ValueError(f"Unknown stage: {stage_name}")
    return STAGES[stage_name](ctx)
