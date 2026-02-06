import json
import os
from typing import Any

from PyPDF2 import PdfReader


SUPPORTED_TEXT_EXTENSIONS = {".txt", ".md", ".rtf", ".csv", ".json"}


def extract_text(file_path: str) -> str:
    """
    Extract raw text from a PDF, plain text file, or JSON file.
    """
    _, ext = os.path.splitext(file_path.lower())
    if ext == ".pdf":
        text = _extract_pdf(file_path)
    elif ext == ".json":
        text = _extract_json(file_path)
    elif ext in SUPPORTED_TEXT_EXTENSIONS:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
    else:
        raise ValueError(
            f"Unsupported file type '{ext or 'unknown'}'. "
            "Upload PDF or UTF-8 text/Markdown/CSV/JSON files."
        )

    normalized = (text or "").strip()
    if not normalized:
        raise ValueError("No readable text could be extracted from the uploaded file.")
    return normalized


def _extract_json(file_path: str) -> str:
    """Read JSON and flatten to readable text (key: value lines and list items)."""
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        data = json.load(f)

    lines: list[str] = []

    def _flatten(obj: Any, prefix: str = "") -> None:
        if obj is None:
            lines.append(f"{prefix}: (null)")
        elif isinstance(obj, bool):
            lines.append(f"{prefix}: {obj}")
        elif isinstance(obj, (int, float)):
            lines.append(f"{prefix}: {obj}")
        elif isinstance(obj, str):
            lines.append(f"{prefix}: {obj}")
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                if isinstance(item, (str, int, float, bool, type(None))):
                    lines.append(f"{prefix}[{i}]: {item}")
                else:
                    _flatten(item, f"{prefix}[{i}]")
        elif isinstance(obj, dict):
            for k, v in obj.items():
                key = f"{prefix}.{k}" if prefix else k
                if isinstance(v, (str, int, float, bool, type(None))):
                    lines.append(f"{key}: {v}")
                else:
                    _flatten(v, key)
        else:
            lines.append(f"{prefix}: {obj}")

    _flatten(data)
    return "\n".join(lines) if lines else json.dumps(data, ensure_ascii=False, indent=2)


def _extract_pdf(file_path: str) -> str:
    reader = PdfReader(file_path)
    pages = []
    for page in reader.pages:
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            pages.append("")
    return "\n".join(pages)
