import asyncio
import logging
import traceback

from aiogram import Dispatcher, Bot, html
from aiogram.types.error_event import ErrorEvent
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import TOKEN, admin_id
from handlers import admin, pagination, booking, common
from database import init_db, add_services

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
    handlers=[
        logging.FileHandler("bot.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

async def main():
    await init_db()
    logger.info("База данных инициализирована!")
    await add_services()

    bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()

    # обработчик для ошибок 
    @dp.errors()
    async def global_errors(event: ErrorEvent):
        # полный текст ошибки
        logger.error(f"Критическая ошибка: {event.exception}", exc_info=True)

        # переводчик ошибки
        ex_traceback = "".join(traceback.format_exception(None, event.exception, event.exception.__traceback__))

        safe_traceback = html.quote(ex_traceback[:3500])
        # отправление ошибки в личку администратора
        try:
            await bot.send_message(
                chat_id=admin_id,
                text=f"<b>Баг в коде!</b>\n\n<code>{safe_traceback}</code>"
            )
        except Exception as send_error:
            logger.error(f"Не удалось отправить сообщение админу: {send_error}")

        if event.update.message:
            await event.update.message.answer("Произошла ошибка! Админ уже оповещен, идет починка!")


    dp.include_routers(
        admin.router,
        pagination.router,
        booking.router,
        common.router
    )

    logger.info("Бот запущен!")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())