# main.py
"""
Telegram + MAX Messenger Bot
Запуск обоих ботов параллельно
"""
import asyncio
import logging
from dotenv import load_dotenv
load_dotenv(override=True)

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

# Импорт настроек
from bot.config import BOT_TOKEN, MAX_API_TOKEN, MAX_USE_POLLING

# Импорт роутеров Telegram
from bot.handlers.base import router as base_router
from bot.handlers.bookings import router as bookings_router
from bot.handlers.finance import router as finance_router
from bot.handlers.tasks import router as tasks_router
from bot.handlers.voice import router as voice_router
from bot.handlers.cleaning_report import router as cleaning_report_router
from bot.handlers.passport import router as passport_router

# Импорт и инициализация кэша
from bot.cache import initialize_cache, periodic_cache_refresh

# Управление ИИ
from bot.config import USE_LOCAL_AI
AI_ROUTER_AVAILABLE = False
if USE_LOCAL_AI:
    try:
        from bot.handlers.ai import router as ai_router
        AI_ROUTER_AVAILABLE = True
    except Exception as e:
        logging.error(f"❌ Ошибка импорта ai_router: {e}")
else:
    logging.info("ℹ️ ИИ отключен через .env (USE_LOCAL_AI=false)")

# MAX Messenger API (MaxAPI library)
MAX_AVAILABLE = False
max_bot = None
max_dp = None
if MAX_API_TOKEN:
    try:
        from bot.max.bot import init_max_bot, start_max_polling, stop_max_bot
        from bot.max.handlers import router as max_router
        max_bot, max_dp = init_max_bot()
        if max_bot:
            MAX_AVAILABLE = True
            logging.info("✅ MAX Messenger (MaxAPI) инициализирован")
    except Exception as e:
        logging.error(f"❌ Ошибка инициализации MAX API: {e}")
else:
    logging.info("ℹ️ MAX API токен не задан")

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def main():
    """Основная функция запуска ботов."""
    if not BOT_TOKEN:
        logger.critical("❌ Не задан TELEGRAM_BOT_TOKEN в .env")
        return

    # Инициализация Telegram бота
    logger.info("🤖 Инициализация Telegram бота...")
    tg_bot = Bot(token=BOT_TOKEN)
    tg_dp = Dispatcher(storage=MemoryStorage())

    # Инициализация глобального кэша
    logger.info("🔄 Инициализация глобального кэша...")
    try:
        await initialize_cache()
        logger.info("✅ Глобальный кэш инициализирован.")
    except Exception as e:
        logger.error(f"❌ Ошибка инициализации кэша: {e}")

    # Запуск фоновой задачи обновления кэша
    cache_refresh_task = asyncio.create_task(periodic_cache_refresh(3600))
    logger.info("🚀 Задача периодического обновления кэша запущена.")

    # Подключение роутеров Telegram
    tg_dp.include_router(base_router)
    tg_dp.include_router(bookings_router)
    tg_dp.include_router(finance_router)
    tg_dp.include_router(tasks_router)
    tg_dp.include_router(voice_router)
    tg_dp.include_router(cleaning_report_router)
    tg_dp.include_router(passport_router)
    logger.info("✅ Роутеры Telegram подключены.")

    if AI_ROUTER_AVAILABLE:
        tg_dp.include_router(ai_router)
        logger.info("✅ Роутер ИИ (/ask) подключен.")
    else:
        logger.info("ℹ️ Роутер ИИ (/ask) НЕ подключен.")

    # Подключение роутеров MAX
    if MAX_AVAILABLE and max_dp:
        max_dp.include_routers(max_router)
        logger.info("✅ Роутеры MAX подключены.")

    logger.info("=" * 50)
    logger.info("🚀 ЗАПУСК БОТОВ")
    logger.info("=" * 50)
    logger.info(f"Telegram Bot: {'✅' if BOT_TOKEN else '❌'}")
    logger.info(f"MAX Bot: {'✅' if MAX_AVAILABLE else 'ℹ️ Отключен'}")
    logger.info("=" * 50)

    # Задачи для обоих ботов
    tg_polling_task = None
    max_polling_task = None

    try:
        # Запуск Telegram polling
        tg_polling_task = asyncio.create_task(tg_dp.start_polling(tg_bot))
        logger.info("✅ Telegram polling запущен")

        # Запуск MAX polling (если включено)
        if MAX_AVAILABLE and MAX_USE_POLLING:
            max_polling_task = asyncio.create_task(start_max_polling())
            logger.info("✅ MAX polling запущен")

        # Ожидание завершения Telegram бота
        await tg_polling_task

    except KeyboardInterrupt:
        logger.info("🛑 Остановка ботов пользователем...")
    except Exception as e:
        logger.critical(f"💥 Критическая ошибка: {e}", exc_info=True)
    finally:
        # Остановка
        logger.info("🛑 Остановка ботов...")

        # Отмена задач
        for task, name in [(cache_refresh_task, "кэш"), (max_polling_task, "MAX")]:
            if task:
                logger.info(f"🛑 Отмена задачи: {name}...")
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    logger.info(f"✅ Задача остановлена: {name}")

        # Закрытие сессий
        await tg_bot.session.close()
        if MAX_AVAILABLE:
            await stop_max_bot()

        logger.info("🛑 Боты остановлены.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Бот остановлен пользователем.")
    except Exception as e:
        logger.critical(f"💥 Критическая ошибка в main(): {e}", exc_info=True)
