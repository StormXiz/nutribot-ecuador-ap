"""Repositorio de usuarios (uno por chat de Telegram)."""

from supabase import Client


class UserRepository:
    def __init__(self, client: Client):
        self.client = client

    def upsert(self, user_id: int, username: str | None, first_name: str | None) -> None:
        self.client.table("users").upsert(
            {"id": user_id, "username": username, "first_name": first_name},
            on_conflict="id",
        ).execute()
