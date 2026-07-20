"""Modelo de un alimento del catálogo (tabla `foods` / RPC `search_foods`)."""

from dataclasses import dataclass

# Nombre de cada nutriente tal como aparece en `foods`, sin el sufijo "_100".
NUTRIENT_KEYS = (
    "kcal",
    "protein",
    "fat",
    "carbs",
    "fiber",
    "fat_sat",
    "fat_mono",
    "fat_poly",
    "cholesterol",
    "calcium",
    "phosphorus",
    "iron",
    "potassium",
    "sodium",
    "zinc",
    "vit_c",
    "vit_a",
    "folate",
    "vit_b12",
)


@dataclass(frozen=True)
class Food:
    id: int
    name: str
    name_en: str | None
    category: str
    unit_base: str  # 'g' | 'ml'
    nutrients_100: dict[str, float | None]  # valores por 100 g/ml, clave = NUTRIENT_KEYS
    match_score: float | None = None

    @classmethod
    def from_row(cls, row: dict) -> "Food":
        return cls(
            id=row["id"],
            name=row["name"],
            name_en=row.get("name_en"),
            category=row["category"],
            unit_base=row["unit_base"],
            nutrients_100={key: row.get(f"{key}_100") for key in NUTRIENT_KEYS},
            match_score=row.get("match_score"),
        )
