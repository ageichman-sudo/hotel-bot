# bot/max/bot.py
"""
Инициализация MAX Messenger бота
Используем библиотеку MaxAPI: https://love-apples.github.io/maxapi/
"""
import logging
from maxapi import Bot, Dispatcher
from bot.config import MAX_API_TOKEN

logger = logging.getLogger(__name__)

# Инициализация бота MaxAPI
max_bot: Bot = None
max_dp: Dispatcher = None

def init_max_bot() -> tuple[Bot, Dispatcher]:
    """
    Инициализирует MAX бота и диспетчер.
    
    Returns:
        tuple[Bot, Dispatcher]: Бот и диспетчер
    """
    global max_bot, max_dp
    
    if not MAX_API_TOKEN:
        logger.warning("⚠️ MAX_API_TOKEN не задан. MAX бот не будет инициализирован.")
        return None, None
    
    try:
        # Создаем бота с токеном
        max_bot = Bot(token=MAX_API_TOKEN)
        
        # Создаем диспетчер
        max_dp = Dispatcher()
        
        # Получаем информацию о боте для проверки
        logger.info("✅ MAX бот инициализирован")
        
        return max_bot, max_dp
        
    except Exception as e:
        logger.error(f"❌ Ошибка инициализации MAX бота: {e}", exc_info=True)
        return None, None


async def start_max_polling():
    """
    Запускает MAX бота в режиме polling.
    Используется для разработки и тестирования.
    """
    global max_bot, max_dp

    if not max_bot or not max_dp:
        logger.warning("⚠️ MAX бот не инициализирован. Пропуск запуска polling.")
        return

    try:
        # Удаляем webhook если есть (для polling режима)
        logger.info("🔕 Удаление webhook для polling режима...")
        try:
            await max_bot.unsubscribe_webhook(url="")
        except Exception as e:
            logger.warning(f"⚠️ Не удалось удалить webhook: {e}")

        # Запускаем polling
        logger.info("🚀 Запуск MAX polling...")
        await max_dp.start_polling(max_bot)

    except Exception as e:
        logger.error(f"❌ Ошибка запуска MAX polling: {e}", exc_info=True)


async def stop_max_bot():
    """
    Корректная остановка MAX бота.
    """
    global max_bot
    
    if max_bot:
        logger.info("🛑 Остановка MAX бота...")
        await max_bot.session.close()
        logger.info("✅ MAX бот остановлен")
