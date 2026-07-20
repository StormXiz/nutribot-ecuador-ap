"""Importa el catálogo de alimentos desde el Excel auditado a Supabase.

Fuente: Tabla de composición química de los alimentos - Ecuador 2021 (USFQ), ya auditada
celda por celda contra el PDF original. Ver hoja "Todos los alimentos" y "Fuentes".

Uso:
    python scripts/import_foods.py [--file RUTA] [--dry-run]

Tolerante a filas inválidas: las reporta como advertencia y sigue con las demás filas en
vez de abortar toda la carga (requisito de la Fase 1 del prompt del proyecto).
"""

import argparse
import logging
import sys
from collections import defaultdict
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import load_config  # noqa: E402
from db.supabase_client import get_client  # noqa: E402
from logging_config import setup_logging  # noqa: E402
from services.text_normalization import normalize_name  # noqa: E402

logger = logging.getLogger(__name__)

DEFAULT_FILE = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "Tabla_composicion_alimentos_Ecuador_2021.xlsx"
)
SHEET_FOODS = "Todos los alimentos"
SHEET_SOURCES = "Fuentes"
CATEGORIA_ML = "Alimentos expresados en 100 ml"

# (columna en el Excel, columna en Supabase)
FOOD_COLUMNS = [
    ("Energía calculada (Kcal)", "kcal_100"),
    ("Proteína (g)", "protein_100"),
    ("Grasa total (g)", "fat_100"),
    ("Carbohidratos (g)", "carbs_100"),
    ("Fibra (g)", "fiber_100"),
    ("AGS (g)", "fat_sat_100"),
    ("AGM (g)", "fat_mono_100"),
    ("AGPI (g)", "fat_poly_100"),
    ("Colesterol (mg)", "cholesterol_100"),
    ("Calcio (mg)", "calcium_100"),
    ("Fósforo (mg)", "phosphorus_100"),
    ("Hierro (mg)", "iron_100"),
    ("Potasio (mg)", "potassium_100"),
    ("Sodio (mg)", "sodium_100"),
    ("Zinc (mg)", "zinc_100"),
    ("Vitamina C (mg)", "vit_c_100"),
    ("Vitamina A (µg ERE)", "vit_a_100"),
    ("Folatos (µg)", "folate_100"),
    ("Vitamina B12 (µg)", "vit_b12_100"),
]


def parse_number(raw: object) -> float | None:
    """Tolera separador decimal ',' o '.' y espacios sueltos (p.ej. '0, 37', '0.4')."""
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return float(raw)

    s = str(raw).strip().replace(" ", "")
    if not s:
        return None
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")

    try:
        return float(s)
    except ValueError:
        return None


def load_sources(ws) -> list[dict]:
    sources = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or not row[0]:
            continue
        sources.append({"code": str(row[0]).strip(), "name": row[1], "detail": row[2]})
    return sources


def load_foods(ws) -> tuple[list[dict], list[str]]:
    headers = [c.value for c in next(ws.iter_rows(min_row=1, max_row=1))]
    col_index = {name: i for i, name in enumerate(headers)}

    required = ["Categoría", "Página PDF", "Fuente", "Alimento", "Nombre en Inglés"] + [
        c for c, _ in FOOD_COLUMNS
    ]
    missing = [c for c in required if c not in col_index]
    if missing:
        raise RuntimeError(f"Faltan columnas esperadas en la hoja '{SHEET_FOODS}': {missing}")

    dup_counter: dict[tuple, int] = defaultdict(int)
    foods: list[dict] = []
    warnings: list[str] = []

    for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        name = row[col_index["Alimento"]]
        category = row[col_index["Categoría"]]
        if not name or not category:
            warnings.append(f"Fila {i}: sin nombre o categoría, se omite")
            continue

        name = str(name).strip()
        category = str(category).strip()
        name_en = row[col_index["Nombre en Inglés"]]
        source_code = row[col_index["Fuente"]]
        source_code = str(source_code).strip() if source_code else None
        page = row[col_index["Página PDF"]]

        name_normalized = normalize_name(name)
        dup_key = (name_normalized, source_code, name_en or "")
        dup_counter[dup_key] += 1

        record = {
            "name": name,
            "name_en": name_en,
            "name_normalized": name_normalized,
            "category": category,
            "source_code": source_code,
            "source_page": int(page) if isinstance(page, (int, float)) else None,
            "dup_seq": dup_counter[dup_key],
            "unit_base": "ml" if category == CATEGORIA_ML else "g",
        }

        for excel_col, db_col in FOOD_COLUMNS:
            raw = row[col_index[excel_col]]
            value = parse_number(raw)
            if raw is not None and str(raw).strip() and value is None:
                warnings.append(f"Fila {i} ({name}): valor no numérico en '{excel_col}': {raw!r}")
            record[db_col] = value

        if record["kcal_100"] is None:
            warnings.append(f"Fila {i} ({name}): sin energía (Kcal) reportada en la fuente")

        foods.append(record)

    return foods, warnings


def upsert_in_batches(client, table: str, records: list[dict], on_conflict: str, batch_size: int = 200) -> None:
    for start in range(0, len(records), batch_size):
        batch = records[start : start + batch_size]
        client.table(table).upsert(batch, on_conflict=on_conflict).execute()


def main() -> None:
    parser = argparse.ArgumentParser(description="Importa foods/food_sources desde el Excel a Supabase")
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE)
    parser.add_argument(
        "--dry-run", action="store_true", help="Solo valida y muestra el resumen, no escribe en Supabase"
    )
    args = parser.parse_args()

    config = load_config()
    setup_logging(config.log_level)

    if not args.file.exists():
        logger.error("No se encontró el archivo: %s", args.file)
        raise SystemExit(1)

    wb = openpyxl.load_workbook(args.file, data_only=True)
    sources = load_sources(wb[SHEET_SOURCES])
    foods, warnings = load_foods(wb[SHEET_FOODS])

    logger.info(
        "Lectura completa",
        extra={
            "extra_fields": {
                "alimentos": len(foods),
                "fuentes": len(sources),
                "advertencias": len(warnings),
            }
        },
    )
    for w in warnings:
        logger.warning(w)

    if args.dry_run:
        logger.info("Dry-run: no se escribió nada en Supabase")
        return

    client = get_client(config)
    upsert_in_batches(client, "food_sources", sources, on_conflict="code")
    upsert_in_batches(
        client, "foods", foods, on_conflict="name_normalized,source_code,name_en_key,dup_seq"
    )
    logger.info("Importación completada")


if __name__ == "__main__":
    main()
