"""Normalización de texto reutilizada por la importación y la resolución de alimentos (Fase 2)."""

import re
import unicodedata


def normalize_name(text: str) -> str:
    """minúsculas, sin tildes/diacríticos, espacios colapsados y sin bordes."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower().strip()
    return re.sub(r"\s+", " ", text)
