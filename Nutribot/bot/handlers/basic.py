"""Comandos básicos: /start y /help."""

from telegram import Update
from telegram.ext import ContextTypes

MENSAJE_START = (
    "¡Hola{nombre}! Soy NutriBot 🥗\n\n"
    "Cuéntame en una frase qué comiste (alimento + cantidad) y te ayudo a llevar "
    "el registro de tus calorías y nutrientes del día.\n\n"
    "Ejemplo: «me comí 150g de pollo a la plancha y un vaso de leche»\n\n"
    "Escribe /help para ver todos los comandos disponibles."
)

MENSAJE_HELP = (
    "Comandos disponibles:\n"
    "/start — Presentación del bot\n"
    "/help — Esta ayuda\n\n"
    "Próximamente: registro de alimentos por texto, /hoy, /falta, /resumen, "
    "/objetivos, /borrar y /editar."
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    nombre = f", {update.effective_user.first_name}" if update.effective_user else ""
    await update.message.reply_text(MENSAJE_START.format(nombre=nombre))


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(MENSAJE_HELP)
