"""Acceso perezoso y compartido a Config/Supabase/repositorios desde los handlers."""

from telegram.ext import ContextTypes

from config import Config
from db.food_repository import FoodRepository
from db.intake_repository import IntakeRepository
from db.supabase_client import get_client
from db.user_repository import UserRepository


def get_config(context: ContextTypes.DEFAULT_TYPE) -> Config:
    return context.bot_data["config"]


def _get_supabase_client(context: ContextTypes.DEFAULT_TYPE):
    if "supabase_client" not in context.bot_data:
        context.bot_data["supabase_client"] = get_client(get_config(context))
    return context.bot_data["supabase_client"]


def get_food_repository(context: ContextTypes.DEFAULT_TYPE) -> FoodRepository:
    return FoodRepository(_get_supabase_client(context))


def get_user_repository(context: ContextTypes.DEFAULT_TYPE) -> UserRepository:
    return UserRepository(_get_supabase_client(context))


def get_intake_repository(context: ContextTypes.DEFAULT_TYPE) -> IntakeRepository:
    return IntakeRepository(_get_supabase_client(context))
