import asyncio
import logging
import os

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("launcher")


async def init_database():
    from quizbot.database.db import init_db
    from quizbot.shared import config

    if not config.MONGODB_URI:
        raise RuntimeError("MONGODB_URI is not set")
    await init_db(uri=config.MONGODB_URI, db_name=config.MONGODB_DB_NAME)
    logger.info("Database initialized")


async def resilient_runner(name, runner):
    while True:
        try:
            logger.info("Starting %s ...", name)
            await runner()
            logger.warning("%s exited; restarting in 10s", name)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("%s crashed; restarting in 10s", name)
        await asyncio.sleep(10)


async def main():
    from quizbot.shared import config

    # Mini App server binds to $PORT (Render) and also answers "/" as health check.
    from quizbot.mini_app.server import run_mini_app_server

    tasks = [asyncio.create_task(resilient_runner("Mini App", run_mini_app_server))]

    await init_database()

    from quizbot.runner_bot.bot import run_runner_bot
    tasks.append(asyncio.create_task(resilient_runner("Runner Bot", run_runner_bot)))

    if config.CREATOR_BOT_TOKEN == config.RUNNER_BOT_TOKEN:
        # Same token can't be polled by two clients (Telegram "Conflict" error).
        logger.warning("Creator Bot skipped: CREATOR_BOT_TOKEN is the same as RUNNER_BOT_TOKEN")
    elif config.CREATOR_BOT_TOKEN and config.API_ID and config.API_HASH:
        from quizbot.creator_bot.bot import run_creator_bot
        tasks.append(asyncio.create_task(resilient_runner("Creator Bot", run_creator_bot)))
    else:
        logger.warning("Creator Bot skipped (CREATOR_BOT_TOKEN / API_ID / API_HASH missing)")

    await asyncio.gather(*tasks)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Stopped by user")
