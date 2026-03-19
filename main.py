# main.py
"""
Telegram + MAX Messenger Bot
Независимый запуск ботов с изолированной обработкой ошибок
"""
import asyncio
import logging
import os
import sys
import time

# Отключаем буферизацию вывода
os.environ['PYTHONUNBUFFERED'] = '1'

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

# Импорт роутера подарочных сертификатов
from bot.gift.handlers import router as gift_router
from bot.gift.db import init_gift_db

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
log_dir = 'logs'
os.makedirs(log_dir, exist_ok=True)

# Прямая запись в файл
def log_to_file(message, level='INFO'):
    try:
        timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
        with open(f'{log_dir}/bot.log', 'a', encoding='utf-8') as f:
            f.write(f'{timestamp} - {level} - {message}\n')
            f.flush()
        if level == 'ERROR':
            with open(f'{log_dir}/error.log', 'a', encoding='utf-8') as f:
                f.write(f'{timestamp} - ERROR - {message}\n')
                f.flush()
    except:
        pass

# Простое логирование в файл
def setup_logging():
    log_file = f'{log_dir}/bot.log'
    
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # File handler с immediate flush
    fh = logging.FileHandler(log_file, encoding='utf-8')
    fh.setLevel(logging.INFO)
    fh.flush = lambda: None  # Dummy flush
    
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
    fh.setFormatter(formatter)
    ch.setFormatter(formatter)
    
    logger.addHandler(fh)
    logger.addHandler(ch)
    
    # Error handler
    error_fh = logging.FileHandler(f'{log_dir}/error.log', encoding='utf-8')
    error_fh.setLevel(logging.ERROR)
    error_fh.setFormatter(formatter)
    logger.addHandler(error_fh)
    
    # Логирование старта
    log_to_file('=== ЗАПУСК БОТА ===')
    
    return logging.getLogger(__name__)

logger = setup_logging()

# Флаги для управления перезапуском
RESTART_DELAY = 5  # секунд между попытками перезапуска
MAX_RESTART_ATTEMPTS = 10  # макс. попыток перезапуска перед остановкой

# Periodic flush для логов
class FlushHandler(logging.Handler):
    def emit(self, record):
        pass  # Пустой handler для flush
    
    def flush(self):
        for handler in logging.getLogger().handlers:
            if hasattr(handler, 'flush'):
                handler.flush()

flush_handler = FlushHandler()
logging.getLogger().addHandler(flush_handler)

# Автоматический flush каждые 30 секунд
async def periodic_log_flush():
    while True:
        await asyncio.sleep(30)
        log_to_file('Periodic flush', 'DEBUG')
        for handler in logging.getLogger().handlers:
            if hasattr(handler, 'flush'):
                try:
                    handler.flush()
                except:
                    pass

async def run_telegram_bot():
    """Запуск Telegram бота с независимой обработкой ошибок."""
    restart_count = 0
    
    # Подключаем роутеры один раз до цикла
    tg_bot = None
    tg_dp = None
    
    while True:
        try:
            if not BOT_TOKEN:
                log_to_file('TELEGRAM_BOT_TOKEN не задан', 'ERROR')
                logger.error("❌ TELEGRAM_BOT_TOKEN не задан. Telegram бот не запущен.")
                return
            
            log_to_file('[Telegram] Инициализация...', 'INFO')
            logger.info("🤖 [Telegram] Инициализация...")
            
            # Создаём бота и диспетчер только при первой инициализации
            if tg_bot is None:
                tg_bot = Bot(token=BOT_TOKEN)
                tg_dp = Dispatcher(storage=MemoryStorage())
                
                # Инициализация кэша
                try:
                    await initialize_cache()
                    logger.info("✅ [Telegram] Кэш инициализирован.")
                except Exception as e:
                    logger.error(f"❌ [Telegram] Ошибка кэша: {e}")
                
                # Запуск обновления кэша
                cache_refresh_task = asyncio.create_task(periodic_cache_refresh(3600))
                
                # Подключение роутеров (только один раз!)
                tg_dp.include_router(base_router)
                tg_dp.include_router(bookings_router)
                tg_dp.include_router(finance_router)
                tg_dp.include_router(tasks_router)
                tg_dp.include_router(voice_router)
                tg_dp.include_router(cleaning_report_router)
                tg_dp.include_router(passport_router)
                tg_dp.include_router(gift_router)
                
                init_gift_db()
                
                if AI_ROUTER_AVAILABLE:
                    tg_dp.include_router(ai_router)
                
                logger.info("✅ [Telegram] Роутеры подключены.")
            
            restart_count = 0  # Сброс счётчика ошибок
            
            # Запуск polling
            logger.info("🚀 [Telegram] Запуск polling...")
            await tg_dp.start_polling(tg_bot)
            
        except asyncio.CancelledError:
            logger.info("🛑 [Telegram] Остановка по запросу...")
            break
        except Exception as e:
            restart_count += 1
            logger.error(
                f"💥 [Telegram] Ошибка (попытка {restart_count}/{MAX_RESTART_ATTEMPTS}): {e}",
                exc_info=True
            )
            if restart_count >= MAX_RESTART_ATTEMPTS:
                logger.critical("❌ [Telegram] Превышено макс. число попыток. Остановка.")
                break
            logger.info(f"⏳ [Telegram] Перезапуск через {RESTART_DELAY} сек...")
            await asyncio.sleep(RESTART_DELAY)


async def run_max_bot():
    """Запуск MAX бота с независимой обработкой ошибок."""
    restart_count = 0
    
    while True:
        try:
            if not MAX_AVAILABLE:
                log_to_file('[MAX] Бот не инициализирован', 'INFO')
                logger.info("ℹ️ [MAX] Бот не инициализирован. Пропуск.")
                return
            
            log_to_file('[MAX] Запуск polling...', 'INFO')
            logger.info("🤖 [MAX] Инициализация...")
            restart_count = 0
            
            logger.info("🚀 [MAX] Запуск polling...")
            await start_max_polling()
            
        except asyncio.CancelledError:
            logger.info("🛑 [MAX] Остановка по запросу...")
            break
        except Exception as e:
            restart_count += 1
            logger.error(
                f"💥 [MAX] Ошибка (попытка {restart_count}/{MAX_RESTART_ATTEMPTS}): {e}",
                exc_info=True
            )
            if restart_count >= MAX_RESTART_ATTEMPTS:
                logger.critical("❌ [MAX] Превышено макс. число попыток. Остановка.")
                break
            logger.info(f"⏳ [MAX] Перезапуск через {RESTART_DELAY} сек...")
            await asyncio.sleep(RESTART_DELAY)


async def main():
    """Основная функция запуска ботов."""
    logger.info("=" * 60)
    logger.info("🚀 ЗАПУСК БОТОВ (независимый)")
    logger.info("=" * 60)
    logger.info(f"Telegram Bot: {'✅' if BOT_TOKEN else '❌'}")
    logger.info(f"MAX Bot: {'✅' if MAX_AVAILABLE else 'ℹ️ Отключен'}")
    logger.info("=" * 60)

    # Создаём задачи для обоих ботов
    tasks = []

    # Задача периодического flush логов
    tasks.append(asyncio.create_task(periodic_log_flush(), name="LogFlush"))

    if BOT_TOKEN:
        tasks.append(asyncio.create_task(run_telegram_bot(), name="Telegram"))

    if MAX_AVAILABLE and MAX_USE_POLLING:
        tasks.append(asyncio.create_task(run_max_bot(), name="MAX"))

    if not tasks:
        logger.error("❌ Нет активных ботов для запуска.")
        return

    logger.info(f"✅ Запущено ботов: {len(tasks)}")
    logger.info("=" * 60)
    
    try:
        # Ожидание завершения всех задач
        await asyncio.gather(*tasks, return_exceptions=True)
    except KeyboardInterrupt:
        logger.info("🛑 Остановка пользователем...")
    except Exception as e:
        logger.critical(f"💥 Критическая ошибка: {e}", exc_info=True)
    finally:
        logger.info("🛑 Завершение работы...")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Боты остановлены пользователем.")
    except Exception as e:
        logger.critical(f"💥 Критическая ошибка в main(): {e}", exc_info=True)

