"""Cálculo nutricional: valor = valor_100 * cantidad / 100.

Los valores nutricionales siempre salen de `Food.nutrients_100` (la base de datos real);
esta función solo escala, nunca inventa ni interpola un valor que la fuente no reporta.
"""

from models.food import Food

# Nutrientes que se guardan como columnas propias en intake_logs; el resto va en micros_json.
MACRO_KEYS = ("kcal", "protein", "carbs", "fat", "fiber")


def calculate_nutrients(food: Food, quantity: float) -> dict[str, float | None]:
    if quantity <= 0:
        raise ValueError("La cantidad debe ser mayor a 0")

    factor = quantity / 100
    result: dict[str, float | None] = {}
    for key, value_100 in food.nutrients_100.items():
        result[key] = round(value_100 * factor, 2) if value_100 is not None else None
    return result


def split_macros_and_micros(nutrients: dict[str, float | None]) -> tuple[dict, dict]:
    macros = {key: nutrients[key] for key in MACRO_KEYS}
    micros = {key: value for key, value in nutrients.items() if key not in MACRO_KEYS}
    return macros, micros
