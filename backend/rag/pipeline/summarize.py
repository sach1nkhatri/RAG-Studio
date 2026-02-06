"""
Generate doc/section/keypoint summaries via LM Studio. Do not invent; cite chunk ids.
"""
import json
import logging
import os
from typing import List, Dict, Any

from .lm_chat import chat_completion

logger = logging.getLogger(__name__)

SUMMARY_SYSTEM = (
    "You are a precise summarizer. Summarize only from the given context. "
    "Do not invent or add information. When stating a fact, cite the source chunk id in brackets, e.g. [chunk 0] or [0]. "
    "Keep the summary concise and factual."
)


def _chunk_context(metadatas: List[Dict]) -> str:
    return "\n\n".join(
        f"[chunk {m.get('chunk_id', i)}]\n{m.get('text', '')}"
        for i, m in enumerate(metadatas)
    )


def doc_summary(
    base_url: str,
    model: str,
    metadatas: List[Dict],
    word_target: int = 300,
    emit: None = None,
) -> str:
    """Single document summary, 200-400 words. Uses all chunks."""
    context = _chunk_context(metadatas)
    if not context.strip():
        return ""
    user = (
        f"Summarize the following document in about {word_target} words. "
        "Use only the given text. Cite chunk ids for key facts, e.g. [0], [1].\n\n"
        f"Document:\n{context}"
    )
    content = chat_completion(
        base_url, model,
        [{"role": "system", "content": SUMMARY_SYSTEM}, {"role": "user", "content": user}],
        temperature=0.2,
        max_tokens=600,
    )
    return content or ""


def section_summaries(
    base_url: str,
    model: str,
    metadatas: List[Dict],
    section_size: int = 5,
    emit: None = None,
) -> List[Dict[str, Any]]:
    """
    Split chunks into sections (e.g. every 5 chunks), summarize each.
    Returns list of {title, summary, startChunk, endChunk}.
    """
    out = []
    for start in range(0, len(metadatas), section_size):
        end = min(start + section_size, len(metadatas))
        section = metadatas[start:end]
        context = _chunk_context(section)
        if not context.strip():
            continue
        user = (
            f"Summarize this section (chunks {start} to {end - 1}) in 2-4 sentences. "
            "Cite chunk ids. Give a short section title (a few words). "
            "Format: Title: <title>\\nSummary: <summary>"
        )
        content = chat_completion(
            base_url, model,
            [{"role": "system", "content": SUMMARY_SYSTEM}, {"role": "user", "content": user}],
            temperature=0.2,
            max_tokens=200,
        )
        if not content:
            continue
        title = "Section"
        summary = content
        if "Title:" in content and "Summary:" in content:
            a, b = content.split("Summary:", 1)
            title = a.replace("Title:", "").strip().strip("'\"").split("\n")[0][:80]
            summary = b.strip()
        out.append({
            "title": title,
            "summary": summary,
            "startChunk": start,
            "endChunk": end,
        })
    return out


def keypoints(
    base_url: str,
    model: str,
    metadatas: List[Dict],
    max_points: int = 15,
) -> List[str]:
    """Bullet-point key facts with chunk citations. For deep mode."""
    context = _chunk_context(metadatas)
    if not context.strip():
        return []
    user = (
        f"List up to {max_points} key points from the document. "
        "One line per point. End each point with a chunk id in brackets, e.g. [0]. "
        "Do not invent.\n\nDocument:\n{context}"
    ).format(context=context)
    content = chat_completion(
        base_url, model,
        [{"role": "system", "content": SUMMARY_SYSTEM}, {"role": "user", "content": user}],
        temperature=0.2,
        max_tokens=500,
    )
    if not content:
        return []
    lines = [ln.strip() for ln in content.split("\n") if ln.strip() and (ln.strip().startswith("-") or ln.strip()[0].isdigit() or "[" in ln)]
    return lines[:max_points]
