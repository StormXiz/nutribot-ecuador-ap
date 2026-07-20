"""Extracción de alimentos y cantidades desde texto libre usando la API de OpenAI.

La IA solo interpreta texto: nunca calcula ni devuelve valores nutricionales, esos
siempre salen de la tabla `foods` (ver services/nutrition_calc.py).
"""

import asyncio
import json
import logging

from openai import APIConnectionError, APITimeoutError, AsyncOpenAI, RateLimitError

from config import Config
from models.extraction import MEALS, ExtractedItem, ExtractionResult
from services.measures import MEASURES_PROMPT_TEXT

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
BASE_DELAY_SECONDS = 1.0
REQUEST_TIMEOUT_SECONDS = 15.0

SYSTEM_PROMPT = f"""Eres un asistente que interpreta mensajes en español donde una persona describe \
lo que comió o bebió. Tu única tarea es EXTRAER alimentos y cantidades del texto, nunca calcular \
ni inventar valores nutricionales: esos siempre vienen de una base de datos aparte.

Para cada alimento mencionado, devuelve:
- raw_text: la descripción del alimento tal como debería buscarse en una base de datos (sin la cantidad)
- quantity: cantidad numérica en gramos o mililitros, o null si no se puede determinar con confianza
- unit: "g" o "ml", o null si no se puede determinar
- meal_hint: una de {list(MEALS)} si el texto lo menciona explícita o claramente, si no null
- needs_clarification: true si falta la cantidad/unidad o el texto es ambiguo
- clarification_reason: por qué, en una frase breve en español (o null si needs_clarification es false)

Medidas coloquiales de referencia que puedes convertir con confianza:
{MEASURES_PROMPT_TEXT}

Para cualquier otra medida ambigua ("una porción", "un plato", "un puñado", "algo de", una unidad \
de una fruta/alimento entero sin peso indicado, etc.) o cuando no se indique ninguna cantidad, marca \
needs_clarification=true en vez de adivinar. Si el texto no describe ningún alimento, devuelve items: []."""

EXTRACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "raw_text": {"type": "string"},
                    "quantity": {"type": ["number", "null"]},
                    "unit": {"type": ["string", "null"], "enum": ["g", "ml", None]},
                    "meal_hint": {"type": ["string", "null"], "enum": [*MEALS, None]},
                    "needs_clarification": {"type": "boolean"},
                    "clarification_reason": {"type": ["string", "null"]},
                },
                "required": [
                    "raw_text",
                    "quantity",
                    "unit",
                    "meal_hint",
                    "needs_clarification",
                    "clarification_reason",
                ],
                "additionalProperties": False,
            },
        }
    },
    "required": ["items"],
    "additionalProperties": False,
}


class ExtractionError(RuntimeError):
    """La IA no pudo interpretar el mensaje (tras reintentos o por un error no recuperable)."""


def _parse(payload: dict) -> ExtractionResult:
    items = [
        ExtractedItem(
            raw_text=item["raw_text"],
            quantity=item["quantity"],
            unit=item["unit"],
            meal_hint=item["meal_hint"] if item["meal_hint"] in MEALS else None,
            needs_clarification=item["needs_clarification"],
            clarification_reason=item["clarification_reason"],
        )
        for item in payload.get("items", [])
    ]
    return ExtractionResult(items=items)


async def extract_food_items(text: str, config: Config) -> ExtractionResult:
    client = AsyncOpenAI(api_key=config.openai_api_key, timeout=REQUEST_TIMEOUT_SECONDS)

    last_error: Exception | None = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = await client.chat.completions.create(
                model=config.openai_model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": text},
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {"name": "extraction", "schema": EXTRACTION_SCHEMA, "strict": True},
                },
                max_completion_tokens=800,
            )
            content = response.choices[0].message.content
            if not content:
                raise ExtractionError("La IA no devolvió contenido")
            return _parse(json.loads(content))
        except (APIConnectionError, APITimeoutError, RateLimitError) as exc:
            last_error = exc
            logger.warning("Fallo temporal de OpenAI (intento %d/%d): %s", attempt, MAX_RETRIES, exc)
            if attempt < MAX_RETRIES:
                await asyncio.sleep(BASE_DELAY_SECONDS * (2 ** (attempt - 1)))
        except ExtractionError:
            raise
        except Exception as exc:  # errores no transitorios: no tiene sentido reintentar
            logger.error("Error no recuperable extrayendo alimentos", exc_info=True)
            raise ExtractionError("No se pudo interpretar el mensaje") from exc

    logger.error("Se agotaron los reintentos con OpenAI", exc_info=last_error)
    raise ExtractionError("No se pudo interpretar el mensaje") from last_error
