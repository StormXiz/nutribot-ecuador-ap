"""Carga y valida la configuración del bot a partir de variables de entorno."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


class ConfigError(RuntimeError):
    """Falta una variable de entorno obligatoria para el modo de ejecución actual."""


def _get(name: str, default: str | None = None) -> str | None:
    return os.getenv(name, default)


def _require(name: str) -> str:
    value = _get(name)
    if not value:
        raise ConfigError(f"Falta la variable de entorno obligatoria: {name}")
    return value


@dataclass(frozen=True)
class Config:
    telegram_bot_token: str
    bot_mode: str
    webhook_url: str | None
    port: int
    openai_api_key: str | None
    openai_model: str
    supabase_url: str | None
    supabase_key: str | None
    default_timezone: str
    log_level: str

    @property
    def is_webhook_mode(self) -> bool:
        return self.bot_mode == "webhook"


def load_config() -> Config:
    bot_mode = _get("BOT_MODE", "polling")
    webhook_url = _get("WEBHOOK_URL")

    if bot_mode == "webhook" and not webhook_url:
        raise ConfigError("BOT_MODE=webhook requiere WEBHOOK_URL")

    return Config(
        telegram_bot_token=_require("TELEGRAM_BOT_TOKEN"),
        bot_mode=bot_mode,
        webhook_url=webhook_url,
        port=int(_get("PORT", "8080")),
        openai_api_key=_get("OPENAI_API_KEY"),
        openai_model=_get("OPENAI_MODEL", "gpt-5.4-nano"),
        supabase_url=_get("SUPABASE_URL"),
        supabase_key=_get("SUPABASE_KEY"),
        default_timezone=_get("DEFAULT_TIMEZONE", "America/Guayaquil"),
        log_level=_get("LOG_LEVEL", "INFO"),
    )
