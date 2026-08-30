# bot/utils/scheduler.py
"""Планировщик вечернего отчёта по отелю (загрузка, касса, сертификаты и т.д.)."""
import asyncio
import logging
from datetime import date, datetime, timedelta

from aiogram import Bot

from bot.config import DAILY_REPORT_TIME, DAILY_REPORT_CHAT_ID

logger = logging.getLogger(__name__)


def _seconds_until(hh_mm: str) -> float:
    """Считает количество секунд до ближайшего наступления времени hh_mm (сегодня или завтра)."""
    now = datetime.now()
    try:
        hour, minute = map(int, hh_mm.strip().split(":"))
    except (ValueError, AttributeError):
        logger.error(f"❌ Неверный формат DAILY_REPORT_TIME: {hh_mm!r}, использую 21:00")
        hour, minute = 21, 0

    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return (target - now).total_seconds()


async def daily_report_loop(bot: Bot):
    """Ежедневно, в момент DAILY_REPORT_TIME, отправляет сводку за день в DAILY_REPORT_CHAT_ID."""
    if not DAILY_REPORT_CHAT_ID:
        logger.info("ℹ️ DAILY_REPORT_CHAT_ID не задан — вечерний отчёт отключен.")
        return

    from bot.handlers.finance import build_summary_text

    logger.info(f"🕒 Вечерний отчёт запланирован на {DAILY_REPORT_TIME} в чат {DAILY_REPORT_CHAT_ID}.")

    while True:
        sleep_seconds = _seconds_until(DAILY_REPORT_TIME)
        logger.info(f"🕒 Следующий вечерний отчёт через {sleep_seconds / 3600:.1f} ч.")
        await asyncio.sleep(sleep_seconds)

        try:
            text = await build_summary_text(date.today())
            await bot.send_message(DAILY_REPORT_CHAT_ID, text, parse_mode="Markdown")
            logger.info("✅ Вечерний отчёт отправлен.")
        except Exception as e:
            logger.error(f"❌ Ошибка отправки вечернего отчёта: {e}", exc_info=True)

        # Пауза, чтобы не попасть повторно в ту же минуту при пересчёте.
        await asyncio.sleep(60)
