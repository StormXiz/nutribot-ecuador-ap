"""Medidas coloquiales de cocina -> gramos/mililitros aproximados.

Son conversiones de referencia estándar (no valores nutricionales), usadas para que el
modelo de IA interprete cantidades como "un vaso" de forma consistente. Solo se incluyen
medidas suficientemente estandarizadas; el resto (p.ej. "una porción", "un plato", "un
puñado") se deja fuera a propósito para que la IA pida aclaración en vez de adivinar,
según el criterio de calidad del proyecto de no inventar cantidades dudosas.
"""

import re

COLLOQUIAL_MEASURES_ML = {
    "vaso": 250,
    "taza": 250,
    "cucharada": 15,
    "cucharadita": 5,
}

MEASURES_PROMPT_TEXT = "\n".join(
    f"- 1 {nombre} ≈ {valor} (ml si es líquido, g si es sólido)"
    for nombre, valor in COLLOQUIAL_MEASURES_ML.items()
)


def parse_quantity_reply(text: str, default_unit: str = "g") -> tuple[float, str] | None:
    """Interpreta la respuesta de un usuario a "¿cuántos gramos/ml fueron?".

    Acepta números ("200", "200g", "250 ml") y las medidas coloquiales conocidas.
    Devuelve None si no se pudo interpretar ninguna cantidad.
    """
    normalized = text.strip().lower()

    for nombre, valor in COLLOQUIAL_MEASURES_ML.items():
        if nombre in normalized:
            return float(valor), default_unit

    match = re.search(r"(\d+[.,]?\d*)\s*(ml|mililitros|g|gr|gramos)?", normalized)
    if not match or not match.group(1):
        return None

    value = float(match.group(1).replace(",", "."))
    unit_raw = match.group(2) or ""
    unit = "ml" if unit_raw.startswith("ml") else ("g" if unit_raw else default_unit)
    return value, unit
