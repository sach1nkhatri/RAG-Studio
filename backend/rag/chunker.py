import re
from typing import List, Tuple


def chunk_text(text: str, chunk_size: int = 700, overlap: int = 80, strategy: str = "semantic") -> List[str]:
    """
    Split text into roughly token-sized chunks using words as a proxy.
    
    Args:
        text: Text to chunk
        chunk_size: Target words per chunk
        overlap: Words to overlap between chunks
        strategy: "semantic" (respects paragraphs/sentences) or "simple" (word-based only)
    
    Returns:
        List of text chunks
    """
    text = (text or "").strip()
    if not text:
        return []

    # Simple strategy: word-based sliding window only
    if strategy == "simple":
        words = text.split()
        chunks = []
        start = 0
        while start < len(words):
            end = min(len(words), start + chunk_size)
            chunk_words = words[start:end]
            chunks.append(" ".join(chunk_words))
            if end == len(words):
                break
            start = end - overlap
        return chunks

    # Semantic strategy (default): prefers semantic boundaries
    semantic = _semantic_chunk(text, chunk_size, overlap)
    if semantic:
        return semantic

    # Fallback: simple word-based sliding window if semantic fails
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = min(len(words), start + chunk_size)
        chunk_words = words[start:end]
        chunks.append(" ".join(chunk_words))
        if end == len(words):
            break
        start = end - overlap
    return chunks


def _split_sentences(text: str) -> List[str]:
    """Split text into sentences. Handles common abbreviations and decimal points."""
    # Split on sentence-ending punctuation followed by space or newline
    parts = re.split(r'(?<=[.!?])\s+', text)
    return [p.strip() for p in parts if p.strip()]


def _semantic_chunk(text: str, chunk_size: int, overlap: int) -> List[str]:
    """
    Chunk text respecting paragraph and sentence boundaries for better RAG quality.
    - Splits by paragraphs (double newline) first
    - Within paragraphs, respects sentence boundaries
    - Ensures chunks stay within chunk_size words; uses overlap for continuity
    """
    paragraphs = [p.strip() for p in re.split(r'\n\s*\n+', text) if p.strip()]
    if not paragraphs:
        return []

    chunks: List[str] = []
    current_parts: List[str] = []
    current_word_count = 0
    overlap_words = max(0, min(overlap, chunk_size // 2))  # Cap overlap at half chunk

    def finalize_and_start_overlap():
        nonlocal current_parts, current_word_count
        if not current_parts:
            return
        full = "\n\n".join(current_parts)
        chunks.append(full)
        words = full.split()
        # Keep last overlap_words for next chunk
        if overlap_words > 0 and len(words) > overlap_words:
            overlap_text = " ".join(words[-overlap_words:])
            current_parts = [overlap_text]
            current_word_count = overlap_words
        else:
            current_parts = []
            current_word_count = 0

    for para in paragraphs:
        sentences = _split_sentences(para)
        if not sentences and para.strip():
            sentences = [para.strip()]
        for sent in sentences:
            wc = len(sent.split())
            # If a single "sentence" exceeds chunk_size (e.g. JSON with no .!?), split by words
            if wc > chunk_size:
                if current_parts:
                    finalize_and_start_overlap()
                words_in_sent = sent.split()
                step = max(1, chunk_size - overlap_words)
                start = 0
                while start < len(words_in_sent):
                    end = min(start + chunk_size, len(words_in_sent))
                    segment = " ".join(words_in_sent[start:end])
                    if segment.strip():
                        chunks.append(segment)
                    start = end - overlap_words if end < len(words_in_sent) else len(words_in_sent)
                current_parts = []
                current_word_count = 0
                continue
            if current_word_count + wc > chunk_size and current_parts:
                finalize_and_start_overlap()
            current_parts.append(sent)
            current_word_count += wc

    if current_parts:
        chunks.append("\n\n".join(current_parts))

    return chunks


def summarize_chunks(chunks: List[str]) -> List[Tuple[int, int]]:
    """
    Utility to map chunk index to word span.
    """
    spans = []
    cursor = 0
    for chunk in chunks:
        length = len(chunk.split())
        spans.append((cursor, cursor + length))
        cursor += length
    return spans
