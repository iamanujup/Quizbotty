"""
Advance Quiz Bot — Runner Bot
python-telegram-bot application startup and lifecycle.
"""

from __future__ import annotations

import asyncio
import logging

from telegram.ext import Application

from quizbot.shared import config

logger = logging.getLogger(__name__)


def build_application() -> Application:
    """Construct the Runner Bot python-telegram-bot Application."""
    if not config.RUNNER_BOT_TOKEN:
        raise RuntimeError("RUNNER_BOT_TOKEN is not set")

    application = Application.builder().token(config.RUNNER_BOT_TOKEN).build()

    from .handlers import register

    register(application)
    return application


async def run_runner_bot(stop_event: asyncio.Event | None = None) -> None:
    """Start Runner Bot and block until stopped or cancelled."""
    application = build_application()
    await application.initialize()
    await application.start()

    try:
        await application.updater.start_polling(
            allowed_updates=["message", "callback_query", "poll_answer", "inline_query"],
            drop_pending_updates=True,
        )

        me = await application.bot.get_me()
        logger.info("Runner Bot started as @%s", me.username)

        own_event = stop_event or asyncio.Event()
        await own_event.wait()
    except asyncio.CancelledError:
        raise
    finally:
        try:
            await application.updater.stop()
        finally:
            await application.stop()
            await application.shutdown()
            logger.info("Runner Bot stopped.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_runner_bot())
