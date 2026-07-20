"""Punto de entrada de NutriBot."""

import logging

from bot.app import run
from config import ConfigError, load_config
from logging_config import setup_logging

logger = logging.getLogger(__name__)


def main() -> None:
    try:
        config = load_config()
    except ConfigError as exc:
        # El logging aún no está configurado si falla la carga de config: se usa print.
        print(f"Error de configuración: {exc}")
        raise SystemExit(1) from exc

    setup_logging(config.log_level)
    logger.info("Configuración cargada", extra={"extra_fields": {"bot_mode": config.bot_mode}})

    run(config)


if __name__ == "__main__":
    main()
