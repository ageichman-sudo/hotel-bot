# bot/max/__init__.py
"""MAX Messenger Bot Integration"""
from bot.max.bot import max_bot, max_dp, start_max_polling, stop_max_bot
from bot.max.handlers import router as max_router

__all__ = ["max_bot", "max_dp", "start_max_polling", "stop_max_bot", "max_router"]
