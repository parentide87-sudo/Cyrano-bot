import os
from datetime import datetime, timedelta
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

# =========================
# REGISTRO DE MENSAJES
# =========================
async def registrar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    if update.message.from_user.is_bot:
        return

    data = context.chat_data.setdefault("messages", [])
    data.append({
        "text": update.message.text,
        "date": datetime.utcnow()
    })

    context.chat_data["messages"] = data[-500:]  # límite seguro


# =========================
# COMANDO /CyranoGet
# =========================
async def cyrano_get(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    user = update.effective_user

    member = await context.bot.get_chat_member(chat.id, user.id)
    if member.status not in ("administrator", "creator"):
        await update.message.reply_text("⛔ Solo administradores pueden invocar a Cyrano.")
        return

    if not context.args:
        await update.message.reply_text(
            "Uso:\n"
            "/CyranoGet 50   → últimos 50 mensajes\n"
            "/CyranoGet 6h   → últimas 6 horas"
        )
        return

    mensajes = context.chat_data.get("messages", [])
    if not mensajes:
        await update.message.reply_text("No hay mensajes para resumir.")
        return

    arg = context.args[0]

    try:
        if arg.endswith("h"):
            horas = int(arg[:-1])
            limite = datetime.utcnow() - timedelta(hours=horas)
            seleccion = [m for m in mensajes if m["date"] > limite]
        else:
            cantidad = int(arg)
            seleccion = mensajes[-cantidad:]
    except:
        await update.message.reply_text("Formato inválido.")
        return

    if not seleccion:
        await update.message.reply_text("No hay mensajes suficientes.")
        return

    texto = " ".join(m["text"] for m in seleccion)
    resumen = resumir(texto)

    await update.message.reply_text(
        f"📜 **Resumen Cyrano**\n\n{resumen}",
        parse_mode="Markdown"
    )


# =========================
# RESUMEN SIMPLE (GRATIS)
# =========================
def resumir(texto: str) -> str:
    frases = [f.strip() for f in texto.split(".") if len(f.strip()) > 20]
    claves = frases[:5]
    return "• " + "\n• ".join(claves)


# =========================
# MAIN
# =========================
def main():
    app = ApplicationBuilder().token(os.getenv("BOT_TOKEN")).build()

    app.add_handler(CommandHandler("CyranoGet", cyrano_get))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, registrar))

    PORT = int(os.environ.get("PORT", 8080))

    app.run_webhook(
        listen="0.0.0.0",
        port=PORT,
        webhook_url=os.environ["WEBHOOK_URL"]
    )


if __name__ == "__main__":
    main()