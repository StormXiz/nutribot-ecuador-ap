"""Estado mutable de un alimento mientras se resuelve dentro de una conversación."""

from dataclasses import dataclass, field

from models.food import Food


@dataclass
class PendingItem:
    raw_text: str
    quantity: float | None
    unit: str | None
    meal: str | None = None
    food: Food | None = None
    candidates: list[Food] = field(default_factory=list)
    skipped: bool = False
    saved: bool = False
