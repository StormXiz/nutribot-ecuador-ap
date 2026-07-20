import openpyxl
import pytest

from scripts.import_foods import FOOD_COLUMNS, load_foods, parse_number

HEADERS = ["Categoría", "Subgrupo", "Página PDF", "Fuente", "Alimento", "Nombre en Inglés"] + [
    c for c, _ in FOOD_COLUMNS
]


def _sheet(rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(HEADERS)
    for row in rows:
        ws.append(row)
    return ws


def _base_row(**overrides):
    row = {
        "Categoría": "Frutas",
        "Subgrupo": None,
        "Página PDF": 21,
        "Fuente": "1",
        "Alimento": "Manzana",
        "Nombre en Inglés": "Apple",
    }
    for col, _ in FOOD_COLUMNS:
        row[col] = None
    row["Energía calculada (Kcal)"] = "52,00"
    row.update(overrides)
    return [row[h] for h in HEADERS]


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("381,07", 381.07),
        ("0, 37", 0.37),  # espacio suelto real del PDF fuente
        ("0.4", 0.4),  # separador decimal inconsistente real del PDF fuente
        (None, None),
        ("", None),
        ("  ", None),
        (12.5, 12.5),
        ("no numérico", None),
    ],
)
def test_parse_number(raw, expected):
    assert parse_number(raw) == expected


def test_load_foods_parses_basic_row():
    ws = _sheet([_base_row()])
    foods, warnings = load_foods(ws)
    assert len(foods) == 1
    assert foods[0]["name"] == "Manzana"
    assert foods[0]["name_normalized"] == "manzana"
    assert foods[0]["kcal_100"] == 52.0
    assert foods[0]["unit_base"] == "g"
    assert warnings == []


def test_load_foods_uses_ml_for_100ml_category():
    ws = _sheet([_base_row(**{"Categoría": "Alimentos expresados en 100 ml"})])
    foods, _ = load_foods(ws)
    assert foods[0]["unit_base"] == "ml"


def test_load_foods_skips_row_without_name_but_keeps_others():
    ws = _sheet([_base_row(**{"Alimento": None}), _base_row()])
    foods, warnings = load_foods(ws)
    assert len(foods) == 1
    assert any("se omite" in w for w in warnings)


def test_load_foods_warns_on_missing_energy_without_dropping_row():
    ws = _sheet([_base_row(**{"Energía calculada (Kcal)": None})])
    foods, warnings = load_foods(ws)
    assert len(foods) == 1
    assert foods[0]["kcal_100"] is None
    assert any("sin energía" in w for w in warnings)


def test_load_foods_assigns_incrementing_dup_seq_to_true_duplicates():
    dup_row = _base_row(**{"Alimento": "Fréjol, negro, grano seco, crudo", "Nombre en Inglés": "Beans, black"})
    ws = _sheet([dup_row, dup_row])
    foods, _ = load_foods(ws)
    assert [f["dup_seq"] for f in foods] == [1, 2]


def test_load_foods_does_not_confuse_same_name_different_source_or_english_name():
    row_a = _base_row(**{"Alimento": "Cereal desayuno, arroz crocante", "Nombre en Inglés": "Crispy rice"})
    row_b = _base_row(**{"Alimento": "Cereal desayuno, arroz crocante", "Nombre en Inglés": "Corn pops"})
    ws = _sheet([row_a, row_b])
    foods, _ = load_foods(ws)
    assert [f["dup_seq"] for f in foods] == [1, 1]
