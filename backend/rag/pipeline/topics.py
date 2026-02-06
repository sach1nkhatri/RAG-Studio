"""
Topics/entities/keywords extraction. Lightweight: TF-IDF keywords, regex+cap entities, k-means topics.
"""
import re
import logging
from collections import Counter
from typing import List, Dict, Any

import numpy as np

from .outline import _kmeans_simple

logger = logging.getLogger(__name__)


def tokenize(text: str) -> List[str]:
    """Simple tokenization: lowercase, alphanumeric tokens, min length 2."""
    text = text.lower()
    tokens = re.findall(r"[a-z0-9]{2,}", text)
    return tokens


def tfidf_keywords(text: str, top_k: int = 25, stop: set = None) -> List[str]:
    """
    TF-IDF over single document: use term frequency only (no idf; single doc).
    So we return top-k most frequent meaningful tokens. Stop set can be common words.
    """
    if stop is None:
        stop = {"the", "and", "for", "are", "but", "not", "you", "all", "can", "had", "her", "his", "was", "one", "our", "out", "has", "have", "this", "that", "with", "from", "they", "been", "were", "will", "would", "there", "their", "what", "when", "which", "while", "about", "into", "more", "other", "some", "than", "then", "these", "could", "should", "after", "before", "being", "does", "just", "only", "over", "same", "such", "them", "into"}
    tokens = tokenize(text)
    if not tokens:
        return []
    cnt = Counter(t for t in tokens if t not in stop)
    return [t for t, _ in cnt.most_common(top_k)]


def entities_simple(text: str, max_entities: int = 30) -> List[str]:
    """
    Simple entity extraction: capitalized phrases (2-5 words) and standalone caps words.
    Limitation: heuristic only; may miss or over-capture.
    """
    seen = set()
    entities = []
    words = text.split()
    i = 0
    while i < len(words):
        w = words[i]
        if w and w[0].isupper() and w.isalnum():
            phrase = [w]
            j = i + 1
            while j < len(words) and len(phrase) < 5 and words[j] and words[j][0].isupper():
                phrase.append(words[j])
                j += 1
            key = " ".join(phrase)
            if key not in seen and 2 <= len(key) <= 60:
                seen.add(key)
                entities.append(key)
            i = j
        else:
            i += 1
    return entities[:max_entities]


def topic_clusters(
    metadatas: List[Dict],
    embeddings: np.ndarray,
    n_topics: int = 5,
) -> List[str]:
    """
    Cluster chunk embeddings; for each cluster take top tfidf keywords from its chunks
    as topic label. Returns list of topic strings.
    """
    if embeddings is None or len(embeddings) == 0 or len(metadatas) == 0:
        return []
    n = min(n_topics, len(metadatas), len(embeddings))
    if n < 1:
        return []
    if n == 1:
        text = metadatas[0].get("text") or ""
        return tfidf_keywords(text, top_k=5)[:3] if text else ["Document"]

    _, labels = _kmeans_simple(embeddings, n)
    topics = []
    for c in range(n):
        idx = np.where(labels == c)[0]
        chunk_texts = [metadatas[i].get("text") or "" for i in idx]
        combined = " ".join(chunk_texts)
        kw = tfidf_keywords(combined, top_k=5)
        topics.append(kw[0] if kw else f"Topic{c + 1}")
    return topics


def extract_topics_json(
    cleaned_text: str,
    metadatas: List[Dict],
    embeddings: np.ndarray,
    n_topics: int = 5,
    n_keywords: int = 25,
    n_entities: int = 30,
) -> Dict[str, List[str]]:
    """
    Build topics.json: { topics: [], entities: [], keywords: [] }.
    """
    keywords = tfidf_keywords(cleaned_text or "", top_k=n_keywords)
    entities = entities_simple(cleaned_text or "", max_entities=n_entities)
    topics = topic_clusters(metadatas or [], embeddings, n_topics=n_topics)
    return {"topics": topics, "entities": entities, "keywords": keywords}
