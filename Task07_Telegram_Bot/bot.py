"""Single-process Telegram interface for DocumentPipeline (polling or webhook)."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import tempfile
from pathlib import Path

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from pipeline import DocumentPipeline, PipelineError

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("document-bot")


def _format_result(result: dict) -> str:
    # Telegram exposes the exact same JSON contract as the local pipeline.
    # Keep internal exception details out of the public chat response.
    public_result = {key: value for key, value in result.items() if key != "error"}
    return json.dumps(public_result, ensure_ascii=False, indent=2)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "أرسل صورة واضحة لوثيقة INN أو Passport أو SNILS، وسأفحص جودتها ثم أتوقع نوعها."
    )


async def receive_image(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    image_file = message.photo[-1] if message.photo else message.document
    if image_file is None:
        await message.reply_text("أرسل صورة للوثيقة من فضلك.")
        return

    max_bytes = context.application.bot_data["pipeline"].max_upload_bytes
    if message.document and message.document.file_size and message.document.file_size > max_bytes:
        await message.reply_text("⚠️ حجم الصورة أكبر من الحد المسموح. أرسل صورة أصغر.")
        return

    pipe: DocumentPipeline = context.application.bot_data["pipeline"]
    suffix = Path(message.document.file_name).suffix if message.document and message.document.file_name else ".jpg"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temp:
        temp_path = Path(temp.name)
    try:
        telegram_file = await context.bot.get_file(image_file.file_id)
        await telegram_file.download_to_drive(custom_path=temp_path)
        result = await asyncio.to_thread(pipe.run, temp_path)
        await message.reply_text(_format_result(result))
    except Exception:
        logger.exception("Failed to process Telegram upload")
        await message.reply_text("⚠️ تعذر إكمال المعالجة. حاول بصورة أخرى لاحقاً.")
    finally:
        temp_path.unlink(missing_ok=True)


def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN is required")
    try:
        pipeline = DocumentPipeline(os.getenv("PIPELINE_CONFIG", "config.yaml"))
    except PipelineError as exc:
        raise SystemExit(f"Pipeline startup failed: {exc}") from exc

    app = Application.builder().token(token).build()
    app.bot_data["pipeline"] = pipeline
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.PHOTO | filters.Document.IMAGE, receive_image))

    mode = os.getenv("BOT_MODE", "polling").strip().lower()
    if mode == "webhook":
        external_url = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
        secret = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")
        if not external_url.startswith("https://"):
            raise SystemExit("Webhook mode requires Render's HTTPS RENDER_EXTERNAL_URL")
        if len(secret) < 16:
            raise SystemExit("Webhook mode requires TELEGRAM_WEBHOOK_SECRET (at least 16 chars)")
        path = os.getenv("TELEGRAM_WEBHOOK_PATH", "telegram-updates").strip("/")
        if not path:
            raise SystemExit("TELEGRAM_WEBHOOK_PATH cannot be empty")
        app.run_webhook(
            listen="0.0.0.0",
            port=int(os.getenv("PORT", "10000")),
            url_path=path,
            webhook_url=f"{external_url}/{path}",
            secret_token=secret,
            allowed_updates=Update.ALL_TYPES,
            bootstrap_retries=-1,
        )
    elif mode == "polling":
        app.run_polling(allowed_updates=Update.ALL_TYPES)
    else:
        raise SystemExit("BOT_MODE must be either 'polling' or 'webhook'")


if __name__ == "__main__":
    main()
