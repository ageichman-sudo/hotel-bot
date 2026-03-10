# bot/max/handlers.py
"""
Обработчики команд для MAX мессенджера
Используем MaxAPI с декораторами и фильтрами
"""
import logging
import calendar
from datetime import date, timedelta
from maxapi import Dispatcher, F
from maxapi.filters.command import Command
from maxapi.enums.parse_mode import ParseMode
from maxapi.types import MessageCreated
from maxapi.utils.inline_keyboard import InlineKeyboardBuilder
from maxapi.types import CallbackButton

from bot.config import ARRIVAL_CATEGORIES, SPA_ROOM_ID, DOPY_INCOME_ID
from bot.api.litepms import (
    search_checkins,
    format_guest_name,
    is_active_status,
    fetch_rooms_by_categories,
    get_cashbox_transactions
)

logger = logging.getLogger(__name__)

# FSM для хранения состояния выбора даты
sales_calendar_state = {}


def create_calendar_keyboard(year: int, month: int):
    """
    Создает inline-клавиатуру с календарем на месяц.
    Возвращает Attachment для отправки.
    """
    # Получаем календарь месяца
    cal = calendar.monthcalendar(year, month)
    month_name = calendar.month_name[month]
    
    builder = InlineKeyboardBuilder()
    
    # Заголовок с навигацией
    builder.row(
        CallbackButton(text="◀️", payload=f"sales_cal_prev_{year}_{month}"),
        CallbackButton(text=f"{month_name} {year}", payload="noop"),
        CallbackButton(text="▶️", payload=f"sales_cal_next_{year}_{month}")
    )
    
    # Дни недели
    builder.row(*[CallbackButton(text=d, payload="noop") for d in ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]])
    
    # Дни месяца
    for week in cal:
        row_buttons = []
        for day in week:
            if day == 0:
                row_buttons.append(CallbackButton(text=" ", payload="noop"))
            else:
                row_buttons.append(CallbackButton(text=str(day), payload=f"sales_day_{year}_{month}_{day}"))
        builder.row(*row_buttons)
    
    # Кнопка отмены
    builder.row(CallbackButton(text="❌ Отмена", payload="sales_cancel"))
    
    return builder.as_markup()


async def show_sales_for_date(event: MessageCreated, target_date: date):
    """Показывает продажи за указанную дату."""
    date_iso = target_date.isoformat()
    transactions = await get_cashbox_transactions(date_iso, date_iso)

    TARGET_INCOME_ID = str(DOPY_INCOME_ID)
    filtered = []
    total_amount = 0.0

    for tx in transactions:
        try:
            price = float(tx.get("price", 0))
            income_id = str(tx.get("income", {}).get("id", ""))
            if price > 0 and income_id == TARGET_INCOME_ID:
                filtered.append(tx)
                total_amount += price
        except (ValueError, TypeError, AttributeError):
            continue

    if not filtered:
        await event.message.answer(f"Нет продаж по статье «допы» за {target_date.strftime('%d.%m.%Y')}.")
        return

    lines = [f"💰 Продажи по статье «допы» за {target_date.strftime('%d.%m.%Y')}:\n"]
    for tx in filtered:
        time_str = tx.get("date", "")[11:16]
        amount = float(tx.get("price", 0))
        comment = tx.get("comment", "").strip() or "—"
        amount_fmt = f"{int(amount):,} ₽".replace(",", " ")
        lines.append(f"🕒 {time_str} | {amount_fmt} | {comment}")

    total_fmt = f"{int(total_amount):,} ₽".replace(",", " ")
    lines.append(f"\n💰 Общая сумма продаж: {total_fmt}")

    # Кнопка для выбора другой даты
    keyboard = InlineKeyboardBuilder()
    keyboard.row(CallbackButton(text="📅 Выбрать другую дату", payload="sales_calendar"))
    attachment = keyboard.as_markup()

    await event.message.answer("\n".join(lines), parse_mode=ParseMode.MARKDOWN, attachments=[attachment])
    logger.info(f"📨 /sales: найдено {len(filtered)} продаж на сумму {total_fmt}")

# Создаем диспетчер для роутера
router = Dispatcher()


# =============================================================================
# Команда /start
# =============================================================================
@router.message_created(Command('start'))
async def cmd_start(event: MessageCreated):
    """Приветственное сообщение и главное меню."""
    keyboard = [
        [
            CallbackButton(text="🏨 Заезды", payload="arrival"),
            CallbackButton(text="💆‍♀️ СПА", payload="spa")
        ],
        [
            CallbackButton(text="📊 Сводка", payload="summary"),
            CallbackButton(text="💰 Продажи", payload="sales")
        ],
        [
            CallbackButton(text="❓ Помощь", payload="help")
        ]
    ]

    welcome_text = (
        "🏨 **Операционный бот отеля**\n\n"
        "Выберите действие:\n\n"
        "/arrival — Заезды на сегодня и завтра\n"
        "/spa — Бронирования СПА\n"
        "/summary — Сводка за сегодня\n"
        "/sales — Продажи по дате\n"
        "/help — Помощь"
    )

    await event.message.answer(
        text=welcome_text,
        parse_mode=ParseMode.MARKDOWN,
        keyboard=InlineKeyboardBuilder().row(*keyboard[0]).row(*keyboard[1]).row(*keyboard[2]).as_markup()
    )
    logger.info(f"📨 /start от {event.message.sender_username or event.message.sender_id}")


# =============================================================================
# Команда /arrival
# =============================================================================
@router.message_created(Command('arrival'))
async def cmd_arrival(event: MessageCreated):
    """Список заездов на сегодня и завтра."""
    if not ARRIVAL_CATEGORIES:
        await event.message.answer("❌ Список категорий для /arrival не настроен.")
        return
    
    try:
        # Получаем номера для категорий
        target_rooms = await fetch_rooms_by_categories(ARRIVAL_CATEGORIES)
        if not target_rooms:
            await event.message.answer(f"❌ Не найдены номера в категориях: {', '.join(ARRIVAL_CATEGORIES)}")
            return
        
        # Поиск заездов
        today = date.today()
        tomorrow = today + timedelta(days=1)
        bookings = await search_checkins(today.isoformat(), tomorrow.isoformat())
        
        # Фильтрация активных заездов
        filtered = [
            b for b in bookings 
            if is_active_status(b.get("status_id")) and str(b["room_id"]) in target_rooms
        ]
        
        if not filtered:
            await event.message.answer("📅 Нет заездов на сегодня и завтра.")
            return
        
        # Группировка по датам
        grouped = {today.isoformat(): [], tomorrow.isoformat(): []}
        for b in filtered:
            d = b["date_in"][:10]
            if d in grouped:
                grouped[d].append(b)
        
        # Формирование ответа
        parts = []
        for d in [today, tomorrow]:
            label = "Сегодня" if d == today else "Завтра"
            entries = grouped[d.isoformat()]
            if entries:
                lines = []
                for b in entries:
                    guest = format_guest_name(b)
                    room_name = target_rooms.get(str(b['room_id']), f"ID {b['room_id']}")
                    total_guests = int(b.get('person', 1)) + int(b.get('person_add', 0))
                    lines.append(f"• {room_name} — {guest} ({total_guests} гостя)")
                parts.append(f"📅 **{label}**, {d.strftime('%d.%m')}:\n" + "\n".join(lines))
            else:
                parts.append(f"📅 **{label}**, {d.strftime('%d.%m')}:\n• Нет заездов")
        
        await event.message.answer("\n\n".join(parts), parse_mode=ParseMode.MARKDOWN)
        logger.info(f"📨 /arrival: найдено {len(filtered)} заездов")
        
    except Exception as e:
        logger.error(f"Ошибка в /arrival: {e}", exc_info=True)
        await event.message.answer(f"❌ Ошибка при получении заездов: {e}")


# =============================================================================
# Команда /spa
# =============================================================================
@router.message_created(Command('spa'))
async def cmd_spa(event: MessageCreated):
    """Бронирования СПА на 3 дня."""
    SPA_ID = SPA_ROOM_ID
    
    try:
        today = date.today()
        after_tomorrow = today + timedelta(days=2)
        bookings = await search_checkins(today.isoformat(), after_tomorrow.isoformat())
        
        # Фильтрация бронирований СПА
        spa_bookings = [
            b for b in bookings
            if str(b.get("room_id")) == str(SPA_ID)
            and b.get("status_id") in ("1", "2", "6", "8")
        ]
        
        if not spa_bookings:
            await event.message.answer("💆‍♀️ Нет бронирований в СПА на 3 дня.")
            return
        
        # Формирование ответа по дням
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
        
        await event.message.answer("\n\n".join(parts), parse_mode=ParseMode.MARKDOWN)
        logger.info(f"📨 /spa: найдено {len(spa_bookings)} бронирований")
        
    except Exception as e:
        logger.error(f"Ошибка в /spa: {e}", exc_info=True)
        await event.message.answer(f"❌ Ошибка при получении бронирований СПА: {e}")


# =============================================================================
# Команда /help
# =============================================================================
@router.message_created(Command('help'))
async def cmd_help(event: MessageCreated):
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
    
    await event.message.answer(help_text, parse_mode=ParseMode.MARKDOWN)
    logger.info(f"📨 /help от {event.message.sender_username or event.message.sender_id}")


# =============================================================================
# Команда /summary
# =============================================================================
@router.message_created(Command('summary'))
async def cmd_summary(event: MessageCreated):
    """Сводка за сегодня: загрузка + СПА + Касса."""
    today = date.today()
    today_str = today.strftime("%d.%m.%Y")
    today_russian = today.strftime("%d-%m-%Y")
    today_iso = today.isoformat()

    lines = [f"📊 **Сводка за сегодня, {today_str}**\n"]

    # 1. ЗАГРУЗКА (Барны + Новые дома)
    lines.append("**🏠 ЗАГРУЗКА**")
    occupancy_categories = ["Барны", "Новые дома"]
    rooms = await fetch_rooms_by_categories(occupancy_categories)
    total_rooms = len(rooms)
    
    checkins = await search_checkins(today_iso, today_iso)
    occupied_rooms = set()
    for b in checkins:
        if is_active_status(b.get("status_id")):
            room_id = str(b.get("room_id", ""))
            date_out = b.get("date_out", "")[:10]
            if date_out >= today_iso and room_id in rooms:
                occupied_rooms.add(room_id)
    
    occupancy_percent = round(len(occupied_rooms) / total_rooms * 100) if total_rooms > 0 else 0
    lines.append(f"  Барны + Новые дома: {len(occupied_rooms)}/{total_rooms} ({occupancy_percent}%)")
    lines.append("")

    # 2. СПА (сессии/брони)
    lines.append("**💆‍♀️ СПА**")
    spa_bookings = await search_checkins(today_iso, today_iso)
    spa_sessions = [
        b for b in spa_bookings
        if str(b.get("room_id")) == str(SPA_ROOM_ID)
        and b.get("status_id") in ("1", "2", "6", "8")
    ]
    lines.append(f"  Сессий (броней): {len(spa_sessions)}")
    
    if spa_sessions:
        spa_lines = []
        for b in spa_sessions[:5]:
            time_in = b.get("date_in", "")[11:16]
            time_out = b.get("date_out", "")[11:16]
            guest = b.get("client_name", "Гость")
            spa_lines.append(f"    🕒 {time_in}-{time_out} | {guest}")
        lines.append("\n".join(spa_lines))
        if len(spa_sessions) > 5:
            lines.append(f"    ... и еще {len(spa_sessions) - 5}")
    lines.append("")

    # 3. КАССА (за сегодня)
    lines.append("**💰 КАССА**")
    transactions = await get_cashbox_transactions(today_russian, today_russian)
    
    today_transactions = []
    total_income = 0.0
    total_expense = 0.0
    
    for tx in transactions:
        tx_date = tx.get("date", "")[:10]
        if tx_date != today_iso:
            continue
        today_transactions.append(tx)
        price = float(tx.get("price", 0))
        if price > 0:
            total_income += price
        else:
            total_expense += abs(price)
    
    lines.append(f"  Операций: {len(today_transactions)}")
    lines.append(f"  Доход: {int(total_income):,} ₽".replace(",", " "))
    lines.append(f"  Расход: {int(total_expense):,} ₽".replace(",", " "))
    lines.append(f"  Оборот: {int(total_income - total_expense):,} ₽".replace(",", " "))
    
    if today_transactions:
        lines.append("\n  Последние операции:")
        for tx in today_transactions[:5]:
            time_val = tx.get("date", "")[11:16]
            price = float(tx.get("price", 0))
            price_fmt = f"{int(price):,} ₽".replace(",", " ")
            sign = "+" if price > 0 else "-"
            comment = tx.get("comment", "")[:25]
            lines.append(f"    🕒 {time_val} {sign}{price_fmt} | {comment}")
    
    lines.append("")
    lines.append("---")
    lines.append("_Данные из LitePMS API_")

    await event.message.answer("\n".join(lines), parse_mode=ParseMode.MARKDOWN)
    logger.info(f"📊 /summary: запрос от {event.message.sender_username or event.message.sender_id}")


# =============================================================================
# Команда /sales
# =============================================================================
@router.message_created(Command('sales'))
async def cmd_sales(event: MessageCreated):
    """Продажи по статье «допы» с выбором даты через календарь."""
    # Показываем календарь для выбора даты
    today = date.today()
    attachment = create_calendar_keyboard(today.year, today.month)
    
    await event.message.answer(
        "📅 **Выберите дату для просмотра продаж**\n\n"
        "Используйте кнопки ◀️ ▶️ для навигации по месяцам.\n"
        "Нажмите на день для просмотра продаж.",
        parse_mode=ParseMode.MARKDOWN,
        attachments=[attachment]
    )
    logger.info(f"📨 /sales: показан календарь пользователю {event.message.sender_id}")


# =============================================================================
# Обработка callback от кнопок
# =============================================================================
@router.message_created(F.message.callback_data)
async def handle_callback(event: MessageCreated):
    """Обработка нажатий на кнопки."""
    callback_data = event.message.callback_data

    logger.info(f"🔘 Callback: {callback_data}")

    # Основные команды
    if callback_data == "arrival":
        await cmd_arrival(event)
    elif callback_data == "spa":
        await cmd_spa(event)
    elif callback_data == "summary":
        await cmd_summary(event)
    elif callback_data == "sales":
        await cmd_sales(event)
    elif callback_data == "help":
        await cmd_help(event)
    
    # Календарь для sales
    elif callback_data == "sales_calendar":
        # Показать календарь на текущий месяц
        today = date.today()
        attachment = create_calendar_keyboard(today.year, today.month)
        await event.message.answer(
            "📅 **Выберите дату для просмотра продаж**",
            parse_mode=ParseMode.MARKDOWN,
            attachments=[attachment]
        )

    # Навигация по месяцам
    elif callback_data.startswith("sales_cal_prev_"):
        _, _, year, month = callback_data.split("_")
        year, month = int(year), int(month)
        # Предыдущий месяц
        month -= 1
        if month < 1:
            month = 12
            year -= 1
        attachment = create_calendar_keyboard(year, month)
        await event.message.answer(
            f"📅 {calendar.month_name[month]} {year}",
            parse_mode=ParseMode.MARKDOWN,
            attachments=[attachment]
        )

    elif callback_data.startswith("sales_cal_next_"):
        _, _, year, month = callback_data.split("_")
        year, month = int(year), int(month)
        # Следующий месяц
        month += 1
        if month > 12:
            month = 1
            year += 1
        attachment = create_calendar_keyboard(year, month)
        await event.message.answer(
            f"📅 {calendar.month_name[month]} {year}",
            parse_mode=ParseMode.MARKDOWN,
            attachments=[attachment]
        )
    
    # Выбор дня
    elif callback_data.startswith("sales_day_"):
        _, _, year, month, day = callback_data.split("_")
        year, month, day = int(year), int(month), int(day)
        target_date = date(year, month, day)
        await show_sales_for_date(event, target_date)
    
    # Отмена
    elif callback_data == "sales_cancel":
        await event.message.answer("❌ Выбор даты отменен.")
    
    # noop - ничего не делать
    elif callback_data == "noop":
        pass
    
    else:
        await event.message.answer(f"⚠️ Неизвестное действие: {callback_data}")


# =============================================================================
# Обработка обычных сообщений
# =============================================================================
@router.message_created(F.message.body.text)
async def handle_text_message(event: MessageCreated):
    """Обработка текстовых сообщений."""
    text = event.message.body.text.strip()
    
    # Игнорируем команды (они обрабатываются выше)
    if text.startswith('/'):
        return
    
    # Эхо-ответ или можно добавить ИИ
    await event.message.answer(
        f"🤖 Получено сообщение: _{text}_\n\n"
        f"Используйте /help для списка команд.",
        parse_mode=ParseMode.MARKDOWN
    )
    logger.info(f"📨 Текст от {event.message.sender_username}: {text[:50]}")
