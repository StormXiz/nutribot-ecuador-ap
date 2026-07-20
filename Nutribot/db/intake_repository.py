"""Repositorio de registros de consumo (`intake_logs`)."""

from datetime import date

from supabase import Client


class IntakeRepository:
    def __init__(self, client: Client):
        self.client = client

    def insert_log(
        self,
        *,
        user_id: int,
        food_id: int | None,
        food_name: str,
        meal: str,
        quantity: float,
        unit: str,
        macros: dict[str, float | None],
        micros: dict[str, float | None],
        consumed_at: date | None = None,
    ) -> None:
        payload = {
            "user_id": user_id,
            "food_id": food_id,
            "food_name": food_name,
            "meal": meal,
            "quantity": quantity,
            "unit": unit,
            "kcal": macros.get("kcal"),
            "protein_g": macros.get("protein"),
            "carbs_g": macros.get("carbs"),
            "fat_g": macros.get("fat"),
            "fiber_g": macros.get("fiber"),
            "micros_json": micros,
        }
        if consumed_at is not None:
            payload["consumed_at"] = consumed_at.isoformat()

        self.client.table("intake_logs").insert(payload).execute()
