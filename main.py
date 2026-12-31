from __future__ import annotations

import asyncio
import logging
import os
import time
from contextlib import suppress

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from bot.config import Settings, load_settings
from bot.db import check_database, init_db
from bot.handlers import router


log = logging.getLogger("liberium")


async def configure_bot(bot: Bot, settings: Settings) -> str:
    """Verify Telegram credentials and required channel rights before polling."""
    me = await bot.get_me()
    if not me.username:
        raise RuntimeError("Telegram did not return a username for this bot.")

    channel = await bot.get_chat(settings.channel_id)
    member = await bot.get_chat_member(chat_id=channel.id, user_id=me.id)
    if member.status not in {"administrator", "creator"}:
        raise RuntimeError(
            "The bot is not an administrator of the required channel. "
            "Add it as a channel administrator and restart."
        )

    if member.status == "administrator" and getattr(member, "can_post_messages", True) is False:
        log.warning(
            "Bot is an administrator of %s but does not have permission to publish posts.",
            settings.channel_id,
        )

    ru_commands = [
        BotCommand(command="start", description="Открыть главное меню"),
        BotCommand(command="help", description="Помощь и поддержка"),
        BotCommand(command="language", description="Изменить язык"),
        BotCommand(command="cancel", description="Отменить действие"),
        BotCommand(command="admin", description="Панель администратора"),
    ]
    en_commands = [
        BotCommand(command="start", description="Open the main menu"),
        BotCommand(command="help", description="Help and support"),
        BotCommand(command="language", description="Change interface language"),
        BotCommand(command="cancel", description="Cancel current action"),
        BotCommand(command="admin", description="Administrator panel"),
    ]
    await bot.set_my_commands(ru_commands, language_code="ru")
    await bot.set_my_commands(en_commands, language_code="en")

    await bot.delete_webhook(drop_pending_updates=False)
    log.info(
        "Telegram connection verified: @%s; required channel: %s",
        me.username,
        settings.channel_id,
    )
    return me.username


async def heartbeat(settings: Settings) -> None:
    """Write an atomic timestamp so Docker can detect a stuck event loop."""
    path = settings.heartbeat_path
    temporary = path.with_name(path.name + ".tmp")
    while True:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_text(str(time.time()), encoding="utf-8")
            temporary.replace(path)
        except OSError:
            log.exception("Could not update the bot heartbeat.")
        await asyncio.sleep(20)


async def main() -> None:
    settings = load_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    os.umask(0o077)
    await init_db(settings.database_path)
    await check_database(settings.database_path)

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dispatcher = Dispatcher()
    dispatcher.include_router(router)

    heartbeat_task: asyncio.Task[None] | None = None
    try:
        username = await configure_bot(bot, settings)
        heartbeat_task = asyncio.create_task(heartbeat(settings), name="liberium-heartbeat")
        log.info("LiberiumBot @%s is starting in persistent polling mode.", username)
        await dispatcher.start_polling(
            bot,
            settings=settings,
            allowed_updates=dispatcher.resolve_used_update_types(),
        )
    finally:
        if heartbeat_task:
            heartbeat_task.cancel()
            with suppress(asyncio.CancelledError):
                await heartbeat_task
        with suppress(OSError):
            settings.heartbeat_path.unlink(missing_ok=True)
        await bot.session.close()
        log.info("LiberiumBot stopped.")


if __name__ == "__main__":
    asyncio.run(main())
