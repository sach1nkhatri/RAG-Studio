import json
import os
from typing import List, Tuple

import faiss
import numpy as np


def build_faiss_index(embeddings: List[List[float]]) -> faiss.IndexFlatL2:
    if not embeddings:
        raise ValueError("No embeddings provided to build index.")
    dim = len(embeddings[0])
    index = faiss.IndexFlatL2(dim)
    index.add(np.array(embeddings).astype("float32"))
    return index


def save_index(index: faiss.IndexFlatL2, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    faiss.write_index(index, path)


def load_index(path: str) -> faiss.IndexFlatL2:
    return faiss.read_index(path)


def save_metadata(path: str, metadatas: List[dict]) -> str:
    meta_path = f"{path}.meta.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadatas, f, ensure_ascii=False, indent=2)
    return meta_path


def load_metadata(path: str) -> List[dict]:
    meta_path = f"{path}.meta.json"
    if not os.path.exists(meta_path):
        return []
    with open(meta_path, "r", encoding="utf-8") as f:
        return json.load(f)


def search(index: faiss.IndexFlatL2, query_vector: List[float], top_k: int = 5) -> Tuple[List[int], List[float]]:
    D, I = index.search(np.array([query_vector]).astype("float32"), top_k)
    return I[0].tolist(), D[0].tolist()


def section_index_path(index_path: str) -> str:
    return f"{index_path}.sections.index"


def section_meta_path(index_path: str) -> str:
    return f"{index_path}.sections.meta.json"


def save_section_meta(index_path: str, section_meta: List[dict]) -> str:
    path = section_meta_path(index_path)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(section_meta, f, ensure_ascii=False, indent=2)
    return path


def load_section_meta(index_path: str) -> List[dict]:
    path = section_meta_path(index_path)
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
