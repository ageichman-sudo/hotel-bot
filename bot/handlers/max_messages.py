# bot/handlers/max_messages.py
"""
Обработчики сообщений от MAX мессенджера
Интеграция с основными функциями телеграм-бота
"""
import logging
from typing import Optional
from aiogram.fsm.context import FSMContext

from bot.api.max import MaxMessage, get_max_client
from bot.api.litepms import search_checkins, format_guest_name, is_active_status
from bot.config import ARRIVAL_CATEGORIES, SPA_ROOM_ID
from datetime import date, timedelta

logger = logging.getLogger(__name__)


class MaxMessageHandler:
    """Обработчик входящих сообщений из MAX."""

    def __init__(self):
        self.client = get_max_client()

    async def handle_message(self, message: MaxMessage):
        """
        Обрабатывает входящее сообщение от пользователя MAX.

        Args:
            message: Объект сообщения из MAX
        """
        if not self.client:
            logger.error("❌ MAX клиент не инициализирован")
            return

        user_text = message.text.strip() if message.text else ""
        chat_id = message.chat_id
        from_user = message.from_user_name or f"User {message.from_user_id}"

        logger.info(f"📨 Сообщение от {from_user} в чате {chat_id}: {user_text[:50]}")

        # Обработка callback (нажатия кнопок)
        if message.callback_data:
            await self._handle_callback(message, message.callback_data)
            return

        # Обработка команд
        if user_text.startswith("/"):
            await self._handle_command(message, user_text)
        else:
            # Обычное сообщение — можно добавить ИИ-ответ
            await self._handle_text_message(message, user_text)

    async def _handle_command(self, message: MaxMessage, command_text: str):
        """Обрабатывает команды (аналогично Telegram)."""
        parts = command_text.split(maxsplit=1)
        command = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        try:
            if command == "/start":
                await self.cmd_start(message)
            elif command == "/arrival":
                await self.cmd_arrival(message)
            elif command == "/spa":
                await self.cmd_spa(message)
            elif command == "/help":
                await self.cmd_help(message)
            else:
                await self.client.send_message(
                    chat_id=message.chat_id,
                    text=f"❌ Неизвестная команда `{command}`\n\nИспользуйте /help для списка команд.",
                    format_type="markdown"
                )
        except Exception as e:
            logger.error(f"Ошибка обработки команды {command}: {e}", exc_info=True)
            await self.client.send_message(
                chat_id=message.chat_id,
                text=f"❌ Произошла ошибка при выполнении команды: {e}"
            )

    async def _handle_callback(self, message: MaxMessage, callback_data: str):
        """Обрабатывает нажатия на кнопки."""
        logger.info(f"🔘 Callback: {callback_data}")

        # Пример обработки callback
        if callback_data.startswith("arrival_"):
            await self.client.send_message(
                chat_id=message.chat_id,
                text="📅 Загрузка списка заездов..."
            )
            await self.cmd_arrival(message)
        elif callback_data.startswith("spa_"):
            await self.client.send_message(
                chat_id=message.chat_id,
                text="💆‍♀️ Загрузка бронирований СПА..."
            )
            await self.cmd_spa(message)

    async def _handle_text_message(self, message: MaxMessage, text: str):
        """Обрабатывает обычное текстовое сообщение."""
        # Здесь можно добавить ИИ-ответ через Ollama
        # Пока просто эхо или заглушка
        await self.client.send_message(
            chat_id=message.chat_id,
            text=f"🤖 Получено сообщение: _{text}_\n\nИспользуйте /help для списка команд.",
            format_type="markdown"
        )

    # --- Команды (аналоги Telegram) ---

    async def cmd_start(self, message: MaxMessage):
        """Приветственное сообщение."""
        keyboard = [
            [
                {"text": "🏨 Заезды", "callback_data": "arrival_today"},
                {"text": "💆‍♀️ СПА", "callback_data": "spa_today"}
            ],
            [
                {"text": "❓ Помощь", "callback_data": "help"}
            ]
        ]

        welcome_text = (
            "🏨 **Операционный бот отеля**\n\n"
            "Выберите действие:\n\n"
            "/arrival — Список заездов\n"
            "/spa — Бронирования СПА\n"
            "/help — Помощь"
        )

        await self.client.send_message(
            chat_id=message.chat_id,
            text=welcome_text,
            format_type="markdown",
            keyboard=keyboard
        )

    async def cmd_arrival(self, message: MaxMessage):
        """Список заездов (аналог /arrival из Telegram)."""
        if not ARRIVAL_CATEGORIES:
            await self.client.send_message(
                chat_id=message.chat_id,
                text="❌ Список категорий для /arrival не настроен."
            )
            return

        # Получаем номера для категорий (упрощённо)
        today = date.today()
        tomorrow = today + timedelta(days=1)

        bookings = await search_checkins(today.isoformat(), tomorrow.isoformat())

        # Фильтруем активные заезды
        filtered = [b for b in bookings if is_active_status(b.get("status_id"))]

        if not filtered:
            await self.client.send_message(
                chat_id=message.chat_id,
                text="📅 Нет заездов на сегодня и завтра."
            )
            return

        # Группировка по датам
        grouped = {today.isoformat(): [], tomorrow.isoformat(): []}
        for b in filtered:
            d = b["date_in"][:10]
            if d in grouped:
                grouped[d].append(b)

        parts = []
        for d in [today, tomorrow]:
            label = "Сегодня" if d == today else "Завтра"
            entries = grouped[d.isoformat()]
            if entries:
                lines = []
                for b in entries:
                    guest = format_guest_name(b)
                    room_name = b.get("room_name", f"ID {b['room_id']}")
                    total_guests = int(b.get('person', 1)) + int(b.get('person_add', 0))
                    lines.append(f"• {room_name} — {guest} ({total_guests} гостя)")
                parts.append(f"📅 **{label}**, {d.strftime('%d.%m')}:\n" + "\n".join(lines))
            else:
                parts.append(f"📅 **{label}**, {d.strftime('%d.%m')}:\n• Нет заездов")

        await self.client.send_message(
            chat_id=message.chat_id,
            text="\n\n".join(parts),
            format_type="markdown"
        )

    async def cmd_spa(self, message: MaxMessage):
        """Бронирования СПА (аналог /spa из Telegram)."""
        SPA_ID = SPA_ROOM_ID
        today = date.today()
        after_tomorrow = today + timedelta(days=2)

        bookings = await search_checkins(today.isoformat(), after_tomorrow.isoformat())

        spa_bookings = [
            b for b in bookings
            if str(b.get("room_id")) == str(SPA_ID)
            and b.get("status_id") in ("1", "2", "6", "8")
        ]

        if not spa_bookings:
            await self.client.send_message(
                chat_id=message.chat_id,
                text="💆‍♀️ Нет бронирований в СПА на 3 дня."
            )
            return

        parts = []
        for i, d in enumerate([today, today + timedelta(days=1), today + timedelta(days=2)]):
            d_str = d.isoformat()
            label = ["Сегодня", "Завтра", "Послезавтра"][i]
            day_label = f"💆‍♀️ **{label}**, {d.strftime('%d.%m')}:"
            entries = [b for b in spa_bookings if b["date_in"][:10] == d_str]

            if entries:
                lines = []
                for b in entries:
                    guest = format_guest_name(b)
                    time_in = b["date_in"][11:16]
                    time_out = b["date_out"][11:16]
                    total_guests = int(b.get("person", 1)) + int(b.get("person_add", 0))
                    lines.append(f"• {guest} ({total_guests} гостя)\n  🕒 {time_in} – {time_out}")
                parts.append(f"{day_label}\n" + "\n".join(lines))
            else:
                parts.append(f"{day_label}\nНет бронирований")

        await self.client.send_message(
            chat_id=message.chat_id,
            text="\n\n".join(parts),
            format_type="markdown"
        )

    async def cmd_help(self, message: MaxMessage):
        """Справка по командам."""
        help_text = (
            "📖 **Помощь**\n\n"
            "Доступные команды:\n\n"
            "/start — Главное меню\n"
            "/arrival — Заезды на сегодня и завтра\n"
            "/spa — Бронирования СПА\n"
            "/help — Эта справка\n\n"
            "Бот интегрирован с LitePMS для управления бронированиями."
        )

        await self.client.send_message(
            chat_id=message.chat_id,
            text=help_text,
            format_type="markdown"
        )


# Глобальный обработчик
max_handler: Optional[MaxMessageHandler] = None


def get_max_handler() -> MaxMessageHandler:
    """Возвращает глобальный обработчик сообщений MAX."""
    global max_handler
    if max_handler is None:
        max_handler = MaxMessageHandler()
    return max_handler
