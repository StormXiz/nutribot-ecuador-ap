"""Estructuras de datos para el resultado de la extracción de alimentos vía IA (Fase 2)."""

from dataclasses import dataclass

MEALS = ("desayuno", "almuerzo", "comida", "merienda", "cena", "otros")


@dataclass(frozen=True)
class ExtractedItem:
    raw_text: str
    quantity: float | None
    unit: str | None  # 'g' | 'ml' | None
    meal_hint: str | None
    needs_clarification: bool
    clarification_reason: str | None


@dataclass(frozen=True)
class ExtractionResult:
    items: list[ExtractedItem]
