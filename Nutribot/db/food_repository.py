"""Repositorio de alimentos: resolución de texto libre contra el catálogo `foods`."""

from supabase import Client

from models.food import Food
from services.text_normalization import normalize_name


class FoodRepository:
    def __init__(self, client: Client):
        self.client = client

    def search(self, query: str, limit: int = 5) -> list[Food]:
        term = normalize_name(query)
        response = self.client.rpc(
            "search_foods", {"search_term": term, "match_limit": limit}
        ).execute()
        return [Food.from_row(row) for row in response.data]

    def get_by_id(self, food_id: int) -> Food | None:
        response = self.client.table("foods").select("*").eq("id", food_id).limit(1).execute()
        rows = response.data
        return Food.from_row(rows[0]) if rows else None
