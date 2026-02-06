import json
import os
import time
from typing import Callable, Dict, List, Optional, Tuple

import requests
import numpy as np

from .chunker import chunk_text
from .embedder import LMStudioEmbedder
from .extractor import extract_text
from .vectorstore import (
    build_faiss_index,
    load_index,
    load_metadata,
    load_section_meta,
    save_index,
    save_metadata,
    section_index_path,
    search,
)


ProgressFn = Callable[[str, Optional[dict]], None]


class RAGEngine:
    def __init__(self, base_url: str, index_dir: str):
        self.embedder = LMStudioEmbedder(base_url)
        self.base_url = base_url.rstrip("/")
        self.index_dir = index_dir

    def vectorize_file(
        self,
        file_path: str,
        bot_id: str,
        emit: Optional[ProgressFn] = None,
        chunk_size: int = 700,
        overlap: int = 80,
        existing_index_path: Optional[str] = None,
    ) -> Tuple[str, List[dict]]:
        def _emit(status: str, data: Optional[dict] = None):
            if emit:
                emit(status, data or {})

        _emit("vectorizing_started")
        raw_text = extract_text(file_path)

        _emit("chunking")
        chunks = [chunk for chunk in chunk_text(raw_text, chunk_size=chunk_size, overlap=overlap) if chunk.strip()]
        if not chunks:
            raise ValueError("No textual content found after processing the document.")

        _emit("embedding_progress", {"current": 0, "total": len(chunks)})
        embeddings = []
        metadatas = []
        chunk_offset = 0

        existing_metadata: List[dict] = []
        index = None
        if existing_index_path and os.path.exists(existing_index_path):
            try:
                from .vectorstore import load_index

                index = load_index(existing_index_path)
                existing_metadata = load_metadata(existing_index_path)
                chunk_offset = len(existing_metadata)
                _emit("resuming_index", {"existingChunks": chunk_offset})
            except Exception:
                index = None
                existing_metadata = []
                chunk_offset = 0
        for idx, chunk in enumerate(chunks):
            if not chunk.strip():
                continue
            try:
                emb = self.embedder.embed_texts([chunk])[0]
                embeddings.append(emb)
                metadatas.append({"chunk_id": idx + chunk_offset, "text": chunk})
                _emit(
                    "embedding_progress",
                    {"current": idx + 1, "total": len(chunks)},
                )
            except Exception as e:
                error_msg = str(e)
                _emit("embedding_error", {"chunk": idx + 1, "error": error_msg})
                raise RuntimeError(
                    f"Failed to embed chunk {idx + 1}/{len(chunks)}: {error_msg}. "
                    "Please check that LM Studio is running and the embedding model is loaded."
                ) from e

        _emit("faiss_building")
        if index:
            index.add(np.array(embeddings).astype("float32"))
            index_path = existing_index_path
            combined_meta = existing_metadata + metadatas
        else:
            index = build_faiss_index(embeddings)
            timestamp = int(time.time())
            index_path = os.path.join(self.index_dir, f"{bot_id}_{timestamp}.index")
            combined_meta = metadatas

        save_index(index, index_path)
        save_metadata(index_path, combined_meta)
        _emit("bot_ready", {"indexPath": index_path})
        return index_path, combined_meta

    def _estimate_tokens(self, text: str) -> int:
        """Rough token estimation: ~4 chars per token."""
        return len(text) // 4

    def _truncate_to_tokens(self, text: str, max_tokens: int) -> str:
        """Truncate text to approximately max_tokens."""
        max_chars = max_tokens * 4
        if len(text) <= max_chars:
            return text
        return text[:max_chars].rsplit(" ", 1)[0] + "..."  # Cut at word boundary

    def _build_prompt(self, system_prompt: str, context: str, user_query: str, max_total_tokens: int = 8500) -> str:
        """
        Build RAG prompt with clear instructions for grounded, cited answers.
        Ensures total prompt stays under max_total_tokens (default 8500 to leave room for response).
        Note: user_query is included here for context, but will also be sent as a separate user message.
        """
        # Estimate tokens for fixed instruction parts (without user query since it's sent separately)
        instructions_template = (
            "Context (retrieved from documents):\n"
            "{context}\n\n"
            "Instructions: Answer the user question using ONLY the context above. "
            "Write in a clear, friendly way for end users. Do NOT mention chunk IDs, "
            "citation numbers, or technical references. Never output <think> or thinking tags. "
            "Be thorough and accurate. If the context doesn't contain relevant information, say so clearly."
        )
        fixed_tokens = self._estimate_tokens(instructions_template.format(context=""))
        
        # Reserve tokens: fixed parts + user query (sent separately) + response buffer (~500 tokens)
        reserved_tokens = fixed_tokens + self._estimate_tokens(user_query) + 500
        available_tokens = max_total_tokens - reserved_tokens
        
        # Truncate system prompt if needed (max 1500 tokens)
        system_max_tokens = min(1500, available_tokens // 2)
        system_prompt_truncated = self._truncate_to_tokens(system_prompt.strip(), system_max_tokens)
        
        # Truncate context to fit remaining tokens
        context_max_tokens = available_tokens - self._estimate_tokens(system_prompt_truncated)
        context_truncated = self._truncate_to_tokens(context, context_max_tokens)
        
        instructions = instructions_template.format(context=context_truncated)
        return f"{system_prompt_truncated}\n\n{instructions}"

    def _call_chat_stream(
        self,
        payload: Dict,
    ):
        url = f"{self.base_url}/v1/chat/completions"
        try:
            resp = requests.post(url, json=payload, stream=True, timeout=120)
            resp.raise_for_status()
            for line in resp.iter_lines():
                if not line:
                    continue
                yield line
        except requests.exceptions.Timeout:
            raise RuntimeError(
                f"Timeout connecting to LM Studio at {self.base_url}. "
                "The chat model may be taking too long to respond. "
                "Please check LM Studio and try again."
            )
        except requests.exceptions.ConnectionError as e:
            raise RuntimeError(
                f"Cannot connect to LM Studio at {self.base_url}. "
                "Please ensure LM Studio is running and the chat model is loaded."
            ) from e
        except requests.HTTPError as e:
            raise RuntimeError(
                f"LM Studio returned an error: {e}. "
                "Please check that the chat model is loaded in LM Studio."
            ) from e

    def _chunk_id_to_section_title(self, chunk_id: int, section_meta: List[dict]) -> str:
        for s in section_meta:
            start = s.get("startChunk", 0)
            end = s.get("endChunk", 0)
            if start <= chunk_id < end:
                return s.get("title", "")
        return ""

    def _build_sources(
        self,
        metadata: List[dict],
        idxs: List[int],
        distances: List[float],
        doc_id: str = "",
        section_meta: Optional[List[dict]] = None,
    ) -> List[dict]:
        section_meta = section_meta or []
        sources = []
        for pos, (idx, d) in enumerate(zip(idxs, distances)):
            if idx < 0 or idx >= len(metadata):
                continue
            item = metadata[idx]
            chunk_id = item.get("chunk_id", idx)
            text = item.get("text", "")
            snippet = (text[:300] + "..." if len(text) > 300 else text) if text else ""
            score = round(1.0 / (1.0 + float(d)), 4) if d is not None else 0.0
            section_title = self._chunk_id_to_section_title(chunk_id, section_meta)
            sources.append({
                "docId": doc_id,
                "chunk_id": chunk_id,
                "score": score,
                "snippet": snippet,
                "sectionTitle": section_title,
            })
        return sources

    def query(
        self,
        index_path: str,
        question: str,
        system_prompt: str,
        temperature: float = 0.4,
        top_p: float = 0.95,
        top_k: int = 2,
        retrieval_mode: Optional[str] = None,
        section_k: int = 3,
        doc_id: str = "",
        max_context_chars: int = 12000,  # ~3k tokens to leave room for system prompt
    ):
        if not os.path.exists(index_path):
            raise FileNotFoundError(f"Index not found at '{index_path}'. Re-upload documents to rebuild it.")

        if retrieval_mode not in ("basic", "hierarchical"):
            sec_path = section_index_path(index_path)
            retrieval_mode = "hierarchical" if os.path.exists(sec_path) else "basic"

        index = load_index(index_path)
        metadata = load_metadata(index_path)
        if not metadata:
            raise ValueError(f"Metadata missing for index '{index_path}'.")

        try:
            query_vec = self.embedder.embed_texts([question])[0]
        except Exception as e:
            raise RuntimeError(
                f"Failed to embed query: {str(e)}. "
                "Please check that LM Studio is running and the embedding model is loaded."
            ) from e

        section_meta = []
        allowed_chunk_ids = None
        sections_used = []
        if retrieval_mode == "hierarchical":
            sec_index_path = section_index_path(index_path)
            if os.path.exists(sec_index_path):
                try:
                    sec_index = load_index(sec_index_path)
                    section_meta = load_section_meta(index_path)
                    if section_meta:
                        sec_idxs, sec_dists = search(sec_index, query_vec, top_k=min(section_k, len(section_meta)))
                        allowed_chunk_ids = set()
                        for si in sec_idxs:
                            if 0 <= si < len(section_meta):
                                s = section_meta[si]
                                start = s.get("startChunk", 0)
                                end = s.get("endChunk", 0)
                                sections_used.append(s.get("title", ""))
                                for cid in range(start, end):
                                    allowed_chunk_ids.add(cid)
                except Exception:
                    allowed_chunk_ids = None
                    section_meta = []

        candidate_k = max(top_k * 2, 20) if allowed_chunk_ids is not None else top_k
        idxs, distances = search(index, query_vec, top_k=min(candidate_k, index.ntotal))

        if allowed_chunk_ids is not None and len(allowed_chunk_ids) > 0:
            chunk_id_by_pos = {}
            for i, idx in enumerate(idxs):
                if 0 <= idx < len(metadata):
                    cid = metadata[idx].get("chunk_id", idx)
                    chunk_id_by_pos[i] = (idx, cid, distances[i] if i < len(distances) else 0.0)
            filtered = [(idx, d) for i, idx in enumerate(idxs) if chunk_id_by_pos.get(i, (None, None, None))[1] in allowed_chunk_ids]
            if len(filtered) >= top_k:
                idxs = [f[0] for f in filtered[:top_k]]
                distances = [f[1] for f in filtered[:top_k]]
            else:
                idxs = idxs[:top_k]
                distances = distances[:top_k] if len(distances) >= top_k else distances

        if len(idxs) > top_k:
            idxs = idxs[:top_k]
            distances = distances[:top_k]

        selected = [metadata[i] for i in idxs if 0 <= i < len(metadata)]
        selected = [item for item in selected if item]

        # Cap total context to stay within LM token limit (~4 chars/token)
        if max_context_chars and max_context_chars > 0:
            total = 0
            truncated = []
            for item in selected:
                text = item.get("text", "")
                if total + len(text) > max_context_chars:
                    remaining = max_context_chars - total
                    if remaining > 200:
                        truncated.append({**item, "text": text[:remaining] + "..."})
                        total = max_context_chars
                    break
                truncated.append(item)
                total += len(text)
            selected = truncated

        if not selected:
            raise ValueError(
                f"I couldn't find any relevant information about '{question}' in the uploaded documents. "
                "Please try:\n"
                "- Rephrasing your question\n"
                "- Uploading documents that contain information about this topic\n"
                "- Checking that the bot has documents attached"
            )

        sources = self._build_sources(metadata, idxs, distances, doc_id=doc_id, section_meta=section_meta)
        context = "\n\n".join([f"[{item['chunk_id']}] {item['text']}" for item in selected])
        # Build prompt with strict token limit (8500 tokens max to stay under 9500 LM limit)
        prompt = self._build_prompt(system_prompt, context, question, max_total_tokens=8500)

        payload = {
            "model": os.getenv("LM_STUDIO_CHAT_MODEL", "google/gemma-3-1b"),
            "stream": True,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": question},
            ],
            "temperature": temperature,
            "top_p": top_p,
        }

        retrieval_meta = {
            "retrievalMode": retrieval_mode,
            "sectionsUsed": sections_used[:10],
            "chunksUsed": len(sources),
            "confidence": "low" if len(sources) < 2 else ("high" if len(sources) >= top_k else "medium"),
        }
        return prompt, sources, self._call_chat_stream(payload), retrieval_meta
