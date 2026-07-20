"""Construye la Application de python-telegram-bot y registra los handlers."""

import logging

from telegram.ext import Application, CommandHandler

from bot.handlers.basic import help_command, start
from bot.handlers.errors import on_error
from config import Config

logger = logging.getLogger(__name__)


def build_application(config: Config) -> Application:
    application = Application.builder().token(config.telegram_bot_token).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))

    application.add_error_handler(on_error)

    return application


def run(config: Config) -> None:
    application = build_application(config)

    if config.is_webhook_mode:
        logger.info("Arrancando en modo webhook", extra={"extra_fields": {"url": config.webhook_url}})
        application.run_webhook(
            listen="0.0.0.0",
            port=config.port,
            url_path=config.telegram_bot_token,
            webhook_url=f"{config.webhook_url}/{config.telegram_bot_token}",
        )
    else:
        logger.info("Arrancando en modo polling")
        application.run_polling(allowed_updates=None)
