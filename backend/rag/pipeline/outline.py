"""
Outline extraction: hierarchical headings from text, or derive from chunk clustering.
"""
import json
import logging
import re
from typing import List, Dict, Any, Tuple

import numpy as np

logger = logging.getLogger(__name__)


def outline_from_headings(text: str) -> List[Dict[str, Any]]:
    """
    Parse markdown-style headings (# ## ###) or lines that look like titles
    (short, possibly title case, at line start). Returns list of {level, title, keyTerms}.
    """
    outline = []
    lines = text.split("\n")
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            m = re.match(r"^(#{1,6})\s+(.+)$", line)
            if m:
                level = len(m.group(1))
                title = m.group(2).strip()[:200]
                outline.append({"level": level, "title": title, "keyTerms": []})
        else:
            if 10 <= len(line) <= 80 and line[0].isupper() and not line.endswith((".", ":", ",")):
                outline.append({"level": 1, "title": line[:200], "keyTerms": []})
    return outline


def outline_from_clustering(
    metadatas: List[Dict],
    embeddings: np.ndarray,
    n_clusters: int = 8,
) -> List[Dict[str, Any]]:
    """
    When document has no clear headings, cluster chunk embeddings with k-means
    and use first chunk of each cluster as section label. Returns same shape as outline_from_headings.
    """
    if embeddings is None or len(embeddings) == 0 or len(metadatas) == 0:
        return []
    n = min(n_clusters, len(metadatas), len(embeddings))
    if n < 2:
        return [{"level": 1, "title": (metadatas[0].get("text") or "")[:200], "keyTerms": []}]

    centroids, labels = _kmeans_simple(embeddings, n)
    outline = []
    seen = set()
    for c in range(n):
        idx = np.where(labels == c)[0]
        if len(idx) == 0:
            continue
        first = int(idx[0])
        if first in seen:
            continue
        seen.add(first)
        text = (metadatas[first].get("text") or "")[:300]
        title = text.split("\n")[0].strip()[:120] if text else f"Section {c + 1}"
        outline.append({"level": 1, "title": title, "keyTerms": []})
    return outline


def _kmeans_simple(embeddings: np.ndarray, k: int, max_iters: int = 30) -> Tuple[np.ndarray, np.ndarray]:
    """Simple k-means in numpy. Returns (centroids, labels)."""
    n, dim = embeddings.shape
    k = min(k, n)
    rng = np.random.default_rng(42)
    idx = rng.choice(n, size=k, replace=False)
    centroids = embeddings[idx].copy()
    labels = np.zeros(n, dtype=int)
    for _ in range(max_iters):
        for i in range(n):
            d = np.linalg.norm(embeddings[i] - centroids, axis=1)
            labels[i] = int(np.argmin(d))
        new_centroids = np.zeros_like(centroids)
        counts = np.zeros(k)
        for i in range(n):
            new_centroids[labels[i]] += embeddings[i]
            counts[labels[i]] += 1
        for c in range(k):
            if counts[c] > 0:
                new_centroids[c] /= counts[c]
        if np.allclose(centroids, new_centroids):
            break
        centroids = new_centroids
    return centroids, labels
