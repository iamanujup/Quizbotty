import asyncio
import logging
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("launcher")


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"Quizbotty is running")

    def log_message(self, format, *args):
        return


def start_health_server():
    port = int(os.environ.get("PORT", "10000"))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    logger.info("Health server listening on port %s", port)
    server.serve_forever()


async def init_database():
    from quizbot.database.db import init_db
    from quizbot.shared import config

    if not config.MONGODB_URI:
        raise RuntimeError("MONGODB_URI is not set")

    await init_db(
        uri=config.MONGODB_URI,
        db_name=config.MONGODB_DB_NAME,
    )
    logger.info("Database initialized")


async def resilient_runner(name, runner):
    while True:
        try:
            await runner()
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("%s stopped unexpectedly; restarting in 10 seconds", name)
            await asyncio.sleep(10)


async def main():
    threading.Thread(target=start_health_server, daemon=True).start()

    await init_database()

    from quizbot.runner_bot.bot import run_runner_bot

    tasks = [
        asyncio.create_task(
            resilient_runner("Runner Bot", run_runner_bot),
            name="runner-bot",
        )
    ]

    await asyncio.gather(*tasks)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Stopped by user")
