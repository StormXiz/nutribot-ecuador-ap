import pytest

from models.food import Food
from services.nutrition_calc import calculate_nutrients, split_macros_and_micros

# Caso real y conocido: "Amaranto, grano seco" tal como está en la fuente auditada
# (Tabla de Composición de Alimentos del Ecuador 2021, USFQ), valores por 100 g.
AMARANTO = Food(
    id=1,
    name="Amaranto, grano seco",
    name_en="Amaranth, grain, dry, uncooked",
    category="Cereales, tubérculos y plátanos",
    unit_base="g",
    nutrients_100={
        "kcal": 381.07,
        "protein": 14.45,
        "fat": 6.51,
        "carbs": 66.17,
        "fiber": 9.30,
        "fat_sat": 1.66,
        "fat_mono": 1.43,
        "fat_poly": 2.89,
        "cholesterol": 0.00,
        "calcium": 153.00,
        "phosphorus": 455.00,
        "iron": 7.59,
        "potassium": 366.00,
        "sodium": 21.00,
        "zinc": 3.18,
        "vit_c": 4.00,
        "vit_a": 0.00,
        "folate": 49.00,
        "vit_b12": 0.00,
    },
)


def test_calculate_nutrients_scales_by_100():
    result = calculate_nutrients(AMARANTO, 100)
    assert result["kcal"] == 381.07
    assert result["protein"] == 14.45


def test_calculate_nutrients_known_case_150g():
    result = calculate_nutrients(AMARANTO, 150)
    # 381.07 * 1.5 = 571.605 -> redondeado a 2 decimales
    assert result["kcal"] == 571.61
    assert result["protein"] == 21.67  # 14.45 * 1.5 = 21.674999... en punto flotante
    assert result["iron"] == 11.38  # 7.59 * 1.5 = 11.385 -> banker's rounding en punto flotante


def test_calculate_nutrients_preserves_none_for_missing_data():
    food = Food(
        id=2, name="X", name_en=None, category="Frutas", unit_base="g",
        nutrients_100={"kcal": 100.0, "protein": None},
    )
    result = calculate_nutrients(food, 50)
    assert result["kcal"] == 50.0
    assert result["protein"] is None


def test_calculate_nutrients_rejects_zero_or_negative_quantity():
    with pytest.raises(ValueError):
        calculate_nutrients(AMARANTO, 0)
    with pytest.raises(ValueError):
        calculate_nutrients(AMARANTO, -10)


def test_split_macros_and_micros():
    nutrients = calculate_nutrients(AMARANTO, 100)
    macros, micros = split_macros_and_micros(nutrients)
    assert set(macros) == {"kcal", "protein", "carbs", "fat", "fiber"}
    assert "iron" in micros and "kcal" not in micros
