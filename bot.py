"""
Entry point for the JetPartners Telegram bot.

Initialises the database, registers routers and starts long polling.
"""

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import settings
from db.database import init_db
from handlers import booking, quick_calc, start

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Bot & Dispatcher
# ---------------------------------------------------------------------------

async def create_bot() -> Bot:
    """Create and return a configured Bot instance."""
    return Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_dispatcher() -> Dispatcher:
    """Create Dispatcher and register all routers."""
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # Router registration order matters — more specific routers first
    dp.include_router(booking.router)
    dp.include_router(quick_calc.router)
    dp.include_router(start.router)

    return dp


# ---------------------------------------------------------------------------
# Startup / Shutdown hooks
# ---------------------------------------------------------------------------

async def on_startup(bot: Bot) -> None:
    """Called once when the bot starts polling."""
    await init_db()

    # get_me() is informational only — a transient network timeout here must not
    # crash the whole process. Long polling has its own reconnect/backoff logic.
    try:
        me = await bot.get_me()
        logger.info("Bot started: @%s (id=%d)", me.username, me.id)
    except Exception as exc:
        logger.warning("get_me() failed on startup, polling will retry: %s", exc)

    if settings.admin_chat_id:
        try:
            await bot.send_message(
                settings.admin_chat_id,
                "✅ <b>JetPartners Bot запущен</b>",
            )
        except Exception as exc:
            logger.warning("Could not notify admin on startup: %s", exc)


async def on_shutdown(bot: Bot) -> None:
    """Called once when the bot stops."""
    logger.info("Bot is shutting down...")
    await bot.session.close()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

async def main() -> None:
    """Bootstrap and run the bot."""
    settings.validate()

    bot = await create_bot()
    dp = create_dispatcher()

    # aiogram 3.x injects `bot: Bot` into startup/shutdown handlers via DI —
    # register the functions directly, NOT via lambda (lambda returns a coroutine
    # object that is never awaited).
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    logger.info("Starting polling...")
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
