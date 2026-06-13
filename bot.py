"""
==================================================================
                Telegram Bot - Jennifer Dev Bot
==================================================================

A Telegram bot developed with Python that allows users to chech 
real-time exchange rates and receive perzonalized greetings.

Author: JenniferP-dev
Technologies: Pyhton, python-telegram-bot, requests, dotenv

"""

import os
import logging

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import CallbackQueryHandler
from telegram.ext import MessageHandler, filters
from db import buscar_por_placa, equipos_por_grupo, resumen_general


# Load enviroment variables from .env file
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError(
        "No se encontró BOT_TOKEN. Revisa que exista un archivo .env"
        "con la línea BOT_TOKEN=tu_token"
    )
#
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

def menu():
    keyboard = [
        [InlineKeyboardButton("1️⃣ Buscar equipo por placa", callback_data="buscar")],
        [InlineKeyboardButton("2️⃣ Ver equipos por ubicación", callback_data="ubicacion")],
        [InlineKeyboardButton("3️⃣ Resumen general", callback_data="resumen")],
        [InlineKeyboardButton("4️⃣ Ayuda", callback_data="ayuda")],
    ]
    return InlineKeyboardMarkup(keyboard)

def menu_grupos():
    grupos = ["Redes", "Biblioteca", "Administrativos", "Robótica", "Sin asignar"]
    teclado = [[InlineKeyboardButton(g, callback_data=f"grupo:{g}")] for g in grupos]
    teclado.append([InlineKeyboardButton("⬅ Volver al menú", callback_data="menu")])
    return InlineKeyboardMarkup(teclado)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = (
        "¡Hola! Soy el bot de inventario del Liceo Roberto Brenes Mesén. \n\n"
        "Elige una opción \n"       
    )
    await update.message.reply_text(message, reply_markup=menu())

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = (
        "📝 Comandos disponibles:\n\n"
        "/start - Mensaje de bienvenida\n"
        "/help - Ver esta ayuda\n\n"
        "_(Próximamente: búsqueda por placa, ubicación, marca y resumen general)_"
    )
    await update.message.reply_text(message, parse_mode="Markdown")

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    option = query.data

    if option == "buscar":
        context.user_data["esperando"] = "placa"
        text = "🔎Escribe la placa que quieres buscar (ejemplo: P-004038):"
        await query.edit_message_text(text)

    elif option == "ubicacion":
        await query.edit_message_text("📍 Elige un grupo:", reply_markup=menu_grupos())

    elif option == "menu":
        await query.edit_message_text("Elige una opción", reply_markup=menu())

    elif option == "resumen":
        resumen = resumen_general()

        lineas_grupo = [f" •{grupo}: {cantidad}" for grupo, cantidad in resumen["por_grupo"]]
        lineas_marca = [f" •{marca}: {cantidad}" for marca, cantidad in resumen["por_marca"]]
        lineas_estado = [f" •{estado}: {cantidad}" for estado, cantidad in resumen["por_estado"]]

        texto = (
            f"📊 *Resumen general del inventario *\n\n"
            f"Total de equipos: *{resumen['total']}*\n\n"
            f"*Por grupo:*\n" + "\n".join(lineas_grupo) + "\n\n"
            f"*Por marca:*\n" + "\n".join(lineas_marca) + "\n\n"
            f"*Por estado:*\n" + "\n".join(lineas_estado)
        )

        await query.edit_message_text(texto, parse_mode="Markdown", reply_markup=menu())


        await query.edit_message_text(text)

    elif option == "ayuda":
        text =(
            "Comandos disponibles:\n\n"
            "/start - Mostrat el menú principal\n"
            "/help - Ver esta ayuda"
        )
        await query.edit_message_text(text)

    elif option.startswith("grupo"):
         grupo = option.split(":", 1)[1]
         equipos = equipos_por_grupo(grupo)

         if not equipos:
             text = f"No hay equipos registrados en *{grupo}*."
         else:
            lineas = [f"•{placa} - {modelo} ({ubicacion})" for placa, modelo, ubicacion in equipos]
            text = f"📍 *{grupo}* ({len(equipos)} equipos):\n\n" + "\n".join(lineas)
        
            await query.edit_message_text(text, parse_mode="Markdown", reply_markup=menu_grupos())
    
    else: 
        await query.edit_message_text("No reconozco esa opción.")

async def recibir_texto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    esperando = context.user_data.get("esperando")

    if esperando == "placa":
        placa = update.message.text.strip().upper()
        equipo = buscar_por_placa(placa)
        
        if equipo is None:
            text = f"❌ No encontré ningún equipo con la placa *{placa}*."
        else:
            text = (
                f"💻 *{equipo['marca']} {equipo['modelo']}*\n"
                f"Placa: {equipo['placa']}\n"
                f"Service Tag: {equipo['service_tag']}\n"
                f"Ubicación: {equipo['ubicacion']}\n"
                f"Grupo: {equipo['grupo']}\n"
                f"Estado: {equipo['estado']}\n"
            )
        context.user_data["esperando"] = None
        await update.message.reply_text(text, parse_mode="Markdown")    
    else:
        await update.message.reply_text(
            "No entendí ese mensaje. Usa /start para ver el menú de opciones."
        )

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logging.error("Ocurrió un error: %s", context.error, exc_info=context.error)

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CallbackQueryHandler(button_handler))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_texto))

    app.add_error_handler(error_handler)

    print("Bot iniciado. Presiona Ctrl+C para detenerlo.")
    app.run_polling()

if __name__ == "__main__":
    main()


