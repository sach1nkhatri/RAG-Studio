"""
Document guide generation: Analyze ~9000 token chunks to produce retrieval prompts.
Stored at upload time for use at query time to stay within LM context limits.
"""
import json
import logging
import re
from typing import Any, Dict, List

from .lm_chat import chat_completion

logger = logging.getLogger(__name__)

# ~4 chars per token, target ~9000 tokens = ~36000 chars. Use ~8000 words (~32000 chars) to be safe.
CHARS_PER_TOKEN = 4
TARGET_TOKENS = 8500
TARGET_CHARS = TARGET_TOKENS * CHARS_PER_TOKEN  # ~34000


def _split_into_analysis_chunks(text: str) -> List[str]:
    """Split text into chunks of ~TARGET_CHARS for LLM analysis."""
    if not text or not text.strip():
        return []
    text = text.strip()
    if len(text) <= TARGET_CHARS:
        return [text]

    chunks: List[str] = []
    # Prefer paragraph boundaries
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n+", text) if p.strip()]
    current = []
    current_len = 0

    for para in paragraphs:
        para_len = len(para) + 2  # +2 for \n\n
        if current_len + para_len > TARGET_CHARS and current:
            chunks.append("\n\n".join(current))
            current = []
            current_len = 0
        current.append(para)
        current_len += para_len

    if current:
        chunks.append("\n\n".join(current))
    return chunks


def _analyze_chunk_prompt(chunk_text: str, chunk_index: int, total_chunks: int) -> str:
    return f"""Analyze this document section ({chunk_index + 1}/{total_chunks}) and produce a structured retrieval guide.

Document section (first ~{TARGET_CHARS} chars):
---
{chunk_text[:TARGET_CHARS]}
---

Respond with a JSON object only, no markdown:
{{
  "summary": "2-3 sentence summary of what this section contains",
  "keyTopics": ["topic1", "topic2", "topic3"],
  "entities": ["person/place/thing mentioned"],
  "questionTypes": ["Example question this section can answer", "Another example"]
}}

Return only valid JSON."""


def generate_document_guide(
    base_url: str,
    model: str,
    cleaned_text: str,
    max_tokens: int = 512,
    timeout: int = 90,
) -> Dict[str, Any]:
    """
    Split document into ~9k token chunks, analyze each with LLM, return document guide.
    """
    chunks = _split_into_analysis_chunks(cleaned_text)
    if not chunks:
        return {"chunks": [], "globalSummary": "", "totalChunks": 0}

    analyzed: List[Dict[str, Any]] = []
    for i, chunk in enumerate(chunks):
        try:
            prompt = _analyze_chunk_prompt(chunk, i, len(chunks))
            resp = chat_completion(
                base_url=base_url,
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                max_tokens=max_tokens,
                timeout=timeout,
            )
            # Extract JSON from response (handle markdown code blocks)
            raw = resp.strip()
            if "```json" in raw:
                raw = raw.split("```json")[1].split("```")[0].strip()
            elif "```" in raw:
                raw = raw.split("```")[1].split("```")[0].strip()
            data = json.loads(raw)
            analyzed.append({
                "chunkIndex": i,
                "summary": data.get("summary", ""),
                "keyTopics": data.get("keyTopics", []),
                "entities": data.get("entities", []),
                "questionTypes": data.get("questionTypes", []),
            })
        except Exception as e:
            logger.warning("Document guide chunk %d analysis failed: %s", i, e)
            analyzed.append({
                "chunkIndex": i,
                "summary": f"(Analysis failed: {str(e)[:80]})",
                "keyTopics": [],
                "entities": [],
                "questionTypes": [],
            })

    # Build global summary from chunk summaries
    summaries = [a.get("summary", "") for a in analyzed if a.get("summary")]
    global_summary = " ".join(summaries)[:1500] if summaries else ""

    return {
        "chunks": analyzed,
        "globalSummary": global_summary,
        "totalChunks": len(analyzed),
    }
