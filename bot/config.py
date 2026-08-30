# bot/config.py
import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logger = logging.getLogger(__name__)

# Обязательные параметры
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
LITEPMS_LOGIN = os.getenv("LITEPMS_LOGIN")
LITEPMS_API_KEY = os.getenv("LITEPMS_API_KEY")

# Для тестового режима не будем требовать обязательные параметры
if not BOT_TOKEN:
    logger.warning("⚠️ TELEGRAM_BOT_TOKEN не задан в .env (требуется для реального запуска)")
    BOT_TOKEN = None

#настройки ИИ
USE_LOCAL_AI = os.getenv("USE_LOCAL_AI", "false").lower() == "true"
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen:1.8b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")

ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID")
CLEANING_REPORTS_CHANNEL_ID_RAW = os.getenv("CLEANING_REPORTS_CHANNEL_ID")
try:
    CLEANING_REPORTS_CHANNEL_ID = int(CLEANING_REPORTS_CHANNEL_ID_RAW) if CLEANING_REPORTS_CHANNEL_ID_RAW else None
except (ValueError, TypeError):
    logger.error(f"❌ Неверный формат CLEANING_REPORTS_CHANNEL_ID в .env: {CLEANING_REPORTS_CHANNEL_ID_RAW}")
    CLEANING_REPORTS_CHANNEL_ID = None

# Список зон для отчетов об уборке из .env
CLEANING_ZONES_RAW = os.getenv("CLEANING_ZONES", "")
CLEANING_ZONES = []
if CLEANING_ZONES_RAW:
    try:
        zones_raw_list = CLEANING_ZONES_RAW.split(';')
        for zone_part in zones_raw_list:
            zone_part = zone_part.strip()
            if ':' in zone_part:
                name, room_id = zone_part.rsplit(':', 1)
                CLEANING_ZONES.append((name.strip(), room_id.strip()))
            else:
                CLEANING_ZONES.append((zone_part, None))
        logger.info(f"✅ Загружено {len(CLEANING_ZONES)} зон уборки из .env")
    except Exception as e:
        logger.error(f"❌ Ошибка парсинга CLEANING_ZONES из .env: {e}")
        CLEANING_ZONES = []
else:
    logger.info("ℹ️ Список зон уборки (CLEANING_ZONES) не задан в .env")
    CLEANING_ZONES = []

#Категории для arrivals
ARRIVAL_CATEGORIES_RAW = os.getenv("ARRIVAL_CATEGORIES", "")
ARRIVAL_CATEGORIES = [cat.strip() for cat in ARRIVAL_CATEGORIES_RAW.split(",") if cat.strip()]

# Константы
BASE_URL = "https://litepms.ru/api"
DB_PATH = Path("tasks.db")
SPA_ROOM_ID = "49518"
DOPY_INCOME_ID = "9534"
CERTIFICATES_INCOME_ID = os.getenv("CERTIFICATES_INCOME_ID", "9534")  # Статья дохода "Сертификаты"
CERTIFICATES_PAY_TYPE_ID = int(os.getenv("CERTIFICATES_PAY_TYPE_ID", "10874"))  # Способ оплаты "Перевод на карту"
FAQ_PATH = Path("faq.json")

# ID способа оплаты по умолчанию (наличные)
DEFAULT_PAY_TYPE_ID = int(os.getenv("DEFAULT_PAY_TYPE_ID", "10874"))

# --- Вечерний отчёт ---
DAILY_REPORT_TIME = os.getenv("DAILY_REPORT_TIME", "21:00")
DAILY_REPORT_CHAT_ID_RAW = os.getenv("DAILY_REPORT_CHAT_ID") or ADMIN_CHAT_ID
try:
    DAILY_REPORT_CHAT_ID = int(DAILY_REPORT_CHAT_ID_RAW) if DAILY_REPORT_CHAT_ID_RAW else None
except (ValueError, TypeError):
    logger.error(f"❌ Неверный формат DAILY_REPORT_CHAT_ID/ADMIN_CHAT_ID: {DAILY_REPORT_CHAT_ID_RAW}")
    DAILY_REPORT_CHAT_ID = None

# --- MAX Messenger API ---
MAX_API_TOKEN = os.getenv("MAX_API_TOKEN")
MAX_API_URL = os.getenv("MAX_API_URL", "https://platform-api.max.ru")
MAX_USE_POLLING = os.getenv("MAX_USE_POLLING", "true").lower() == "true"
MAX_WEBHOOK_URL = os.getenv("MAX_WEBHOOK_URL")

if MAX_API_TOKEN:
    logger.info("✅ MAX API токен найден")
else:
    logger.info("ℹ️ MAX API токен не задан (MAX_API_TOKEN)")
