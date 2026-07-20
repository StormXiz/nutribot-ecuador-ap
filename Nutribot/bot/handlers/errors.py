"""Manejo global de errores: registra el traceback y responde con un mensaje amable."""

import logging

from telegram import Update
from telegram.error import TelegramError
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)

MENSAJE_ERROR_USUARIO = (
    "Ups, algo falló procesando tu mensaje. Ya quedó registrado, "
    "por favor intenta de nuevo en un momento."
)


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Excepción no controlada", exc_info=context.error)

    if isinstance(update, Update) and update.effective_chat:
        try:
            await context.bot.send_message(
                chat_id=update.effective_chat.id, text=MENSAJE_ERROR_USUARIO
            )
        except TelegramError:
            logger.error("No se pudo notificar el error al usuario", exc_info=True)
