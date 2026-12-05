"""Resolve the Runner Bot's username so Creator Bot share links open the Runner Bot."""
from __future__ import annotations

import copy
import logging
import os
from typing import Optional

import aiohttp

from quizbot.shared import config

logger = logging.getLogger(__name__)

_cached: Optional[str] = None


async def get_runner_username() -> Optional[str]:
    """RUNNER_BOT_USERNAME env var if set, else ask Telegram (getMe) once and cache."""
    global _cached
    if _cached:
        return _cached
    env_name = (os.getenv("RUNNER_BOT_USERNAME") or "").strip().lstrip("@")
    if env_name:
        _cached = env_name
        return _cached
    if not config.RUNNER_BOT_TOKEN:
        return None
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get(
                f"https://api.telegram.org/bot{config.RUNNER_BOT_TOKEN}/getMe",
                timeout=aiohttp.ClientTimeout(total=10),
            ) as r:
                data = await r.json()
        _cached = (data.get("result") or {}).get("username")
    except Exception as exc:
        logger.warning("Could not resolve runner bot username: %s", exc)
    return _cached


async def get_runner_me(client):
    """Creator client's get_me(), but with .username replaced by the Runner Bot's."""
    me = await client.get_me()
    name = await get_runner_username()
    if name:
        me = copy.copy(me)
        me.username = name
    return me
