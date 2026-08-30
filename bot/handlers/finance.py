from aiogram import Router, F, types
from aiogram.filters import Command
from datetime import date, datetime, timedelta
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
import calendar

from bot.api.litepms import (
    get_cashbox_transactions,
    add_cashbox_transaction,
    search_checkins,
    fetch_rooms_by_categories,
    is_active_status
)
from bot.utils.permissions import can_access_command
from bot.utils.db import get_active_tasks
from bot.gift.handlers import get_certificates_count_by_date
from bot.config import DOPY_INCOME_ID, SPA_ROOM_ID

router = Router()


def create_calendar_keyboard(year: int, month: int) -> InlineKeyboardMarkup:
    """Создает inline-клавиатуру с календарем на месяц."""
    cal = calendar.monthcalendar(year, month)
    month_name = calendar.month_name[month]
    
    keyboard = []
    
    # Заголовок с навигацией
    keyboard.append([
        InlineKeyboardButton(text="◀️", callback_data=f"sales_cal_prev_{year}_{month}"),
        InlineKeyboardButton(text=f"{month_name} {year}", callback_data="noop"),
        InlineKeyboardButton(text="▶️", callback_data=f"sales_cal_next_{year}_{month}")
    ])
    
    # Дни недели
    keyboard.append([InlineKeyboardButton(text=d, callback_data="noop") for d in ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]])
    
    # Дни месяца
    for week in cal:
        row = []
        for day in week:
            if day == 0:
                row.append(InlineKeyboardButton(text=" ", callback_data="noop"))
            else:
                row.append(InlineKeyboardButton(text=str(day), callback_data=f"sales_day_{year}_{month}_{day}"))
        keyboard.append(row)
    
    # Кнопка отмены
    keyboard.append([InlineKeyboardButton(text="❌ Отмена", callback_data="sales_cancel")])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard, resize_keyboard=True)


async def show_sales_for_date(message: Message, target_date: date, edit: bool = False):
    """Показывает продажи по статье «допы» за указанную дату."""
    # LitePMS API использует формат DD-MM-YYYY
    date_russian = target_date.strftime("%d-%m-%Y")
    transactions = await get_cashbox_transactions(date_russian, date_russian)

    TARGET_INCOME_ID = str(DOPY_INCOME_ID)
    filtered = []
    total_amount = 0.0
    
    # Дата для фильтрации (берем только дату, без времени)
    target_date_str = target_date.strftime("%Y-%m-%d")[:10]

    for tx in transactions:
        try:
            price = float(tx.get("price", 0))
            # income может быть dict или None
            income = tx.get("income", {})
            if isinstance(income, dict):
                income_id = str(income.get("id", ""))
            else:
                income_id = ""
            
            # Получаем дату транзакции и сравниваем с целевой
            tx_date = tx.get("date", "")[:10]  # "2026-02-21 13:49" -> "2026-02-21"
            
            # Фильтруем: дата совпадает И (статья 9534 ИЛИ income_id = 0)
            if tx_date == target_date_str and price > 0 and (income_id == TARGET_INCOME_ID or income_id == "0"):
                filtered.append(tx)
                total_amount += price
        except (ValueError, TypeError, AttributeError):
            continue

    if not filtered:
        text = f"📭 Нет продаж по статье «допы» за {target_date.strftime('%d.%m.%Y')}."
        if edit:
            await message.edit_text(text)
        else:
            await message.answer(text)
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
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="📅 Выбрать другую дату", callback_data="sales_calendar")]],
        resize_keyboard=True
    )

    text = "\n".join(lines)
    if edit:
        await message.edit_text(text, reply_markup=keyboard)
    else:
        await message.answer(text, reply_markup=keyboard)

# --- /sales ---
@router.message(Command("sales"))
async def cmd_sales(message: Message):
    """Показывает продажи по статье дохода 9534 с выбором даты через календарь."""

    # Проверка прав через can_access_command
    if not can_access_command(message.from_user.id, "/sales"):
        await message.answer("❌ У вас нет прав для выполнения этой команды.")
        return

    # Показываем календарь для выбора даты
    today = date.today()
    keyboard = create_calendar_keyboard(today.year, today.month)
    
    await message.answer(
        "📅 **Выберите дату для просмотра продаж**\n\n"
        "Используйте кнопки ◀️ ▶️ для навигации по месяцам.\n"
        "Нажмите на день для просмотра продаж.",
        parse_mode="Markdown",
        reply_markup=keyboard
    )


@router.message(Command("cashall"))
async def cmd_cashall(message: Message):
    """Показывает ВСЕ кассовые операции (последние 100)."""
    import logging
    logger = logging.getLogger(__name__)

    # Проверка прав через can_access_command
    if not can_access_command(message.from_user.id, "/cash"):
        await message.answer("❌ У вас нет прав для выполнения этой команды.")
        return

    logger.info(f"💰 /cashall: запрос от пользователя {message.from_user.id}")

    # Получаем все операции (API возвращает последние 100)
    transactions = await get_cashbox_transactions("", "")

    if not transactions:
        await message.answer("📭 Нет кассовых операций.")
        return

    logger.info(f"   Получено операций: {len(transactions)}")

    # Разделяем на доходы и расходы
    incomes = []
    expenses = []
    total_income = 0.0
    total_expense = 0.0

    for tx in transactions:
        try:
            price = float(tx.get("price", 0))
            date_val = tx.get("date", "N/A")
            comment = tx.get("comment", "")[:40]
            
            # Статья
            income = tx.get("income", {})
            expense = tx.get("expense", {})
            if isinstance(income, dict) and income.get("id", 0) > 0:
                article = income.get("title", "") or income.get("name", "")
            elif isinstance(expense, dict) and expense.get("id", 0) > 0:
                article = expense.get("title", "") or expense.get("name", "")
            else:
                article = "(не указана)"

            if price > 0:
                incomes.append({"date": date_val, "price": price, "comment": comment, "article": article})
                total_income += price
            else:
                expenses.append({"date": date_val, "price": abs(price), "comment": comment, "article": article})
                total_expense += abs(price)
        except Exception as e:
            logger.warning(f"Ошибка обработки транзакции: {e}")

    # Формируем отчет
    lines = [f"💰 **Кассовые операции (всего: {len(transactions)})**\n"]

    # Доходы
    if incomes:
        lines.append(f"**📈 ДОХОДЫ ({len(incomes)}): {int(total_income):,} ₽**\n".replace(",", " "))
        for tx in incomes[:20]:  # Показываем первые 20
            time_val = tx["date"][11:16] if len(tx["date"]) > 11 else "N/A"
            price_fmt = f"{int(tx['price']):,} ₽".replace(",", " ")
            lines.append(f"  🕒 {time_val} | {price_fmt} | {tx['article'][:20]} | {tx['comment']}")
        if len(incomes) > 20:
            lines.append(f"  ... и еще {len(incomes) - 20} операций")

    # Расходы
    if expenses:
        lines.append(f"\n**📉 РАСХОДЫ ({len(expenses)}): {int(total_expense):,} ₽**\n".replace(",", " "))
        for tx in expenses[:20]:
            time_val = tx["date"][11:16] if len(tx["date"]) > 11 else "N/A"
            price_fmt = f"{int(tx['price']):,} ₽".replace(",", " ")
            lines.append(f"  🕒 {time_val} | {price_fmt} | {tx['article'][:20]} | {tx['comment']}")
        if len(expenses) > 20:
            lines.append(f"  ... и еще {len(expenses) - 20} операций")

    # Итого
    lines.append("")
    lines.append(f"**💵 ОБОРОТ: {int(total_income - total_expense):,} ₽**".replace(",", " "))

    # Разбиваем на части если текст слишком длинный
    full_text = "\n".join(lines)
    if len(full_text) > 4000:
        parts = [full_text[i:i+4000] for i in range(0, len(full_text), 4000)]
        for part in parts:
            await message.answer(part, parse_mode="Markdown")
    else:
        await message.answer(full_text, parse_mode="Markdown")


async def build_summary_text(target_date: date) -> str:
    """
    Строит текст сводки за указанную дату: загрузка (Барны + Новые дома),
    заезды/выезды, СПА, касса, сертификаты и открытые задачи.
    Используется и командой /summary, и вечерним автоматическим отчётом.
    """
    target_str = target_date.strftime("%d.%m.%Y")
    target_russian = target_date.strftime("%d-%m-%Y")
    target_iso = target_date.isoformat()

    lines = [f"📊 **Сводка за {target_str}**\n"]

    # =============================================================================
    # 1. ЗАГРУЗКА (Барны + Новые дома)
    # =============================================================================
    lines.append("**🏠 ЗАГРУЗКА**")

    # Категории для загрузки
    occupancy_categories = ["Барны", "Новые дома"]
    rooms = await fetch_rooms_by_categories(occupancy_categories)
    total_rooms = len(rooms)

    # Ищем заезды и проживания на указанную дату
    checkins = await search_checkins(target_iso, target_iso)

    # Считаем занятые номера
    occupied_rooms = set()
    for b in checkins:
        if is_active_status(b.get("status_id")):
            room_id = str(b.get("room_id", ""))
            # Проверяем дату выезда - гость проживает в этот день
            date_out = b.get("date_out", "")[:10]
            if date_out >= target_iso and room_id in rooms:
                occupied_rooms.add(room_id)

    occupancy_percent = round(len(occupied_rooms) / total_rooms * 100) if total_rooms > 0 else 0

    lines.append(f"  Барны + Новые дома: {len(occupied_rooms)}/{total_rooms} ({occupancy_percent}%)")
    lines.append("")

    # =============================================================================
    # 2. ЗАЕЗДЫ / ВЫЕЗДЫ
    # =============================================================================
    lines.append("**🚪 ЗАЕЗДЫ / ВЫЕЗДЫ**")

    arrivals_today = [
        b for b in checkins
        if is_active_status(b.get("status_id")) and b.get("date_in", "")[:10] == target_iso
    ]
    departures = await search_checkins(target_iso, target_iso, search_type="checkout")
    departures_today = [b for b in departures if b.get("date_out", "")[:10] == target_iso]

    lines.append(f"  Заехало: {len(arrivals_today)}")
    lines.append(f"  Выехало: {len(departures_today)}")
    lines.append("")

    # =============================================================================
    # 3. СПА (сессии/брони)
    # =============================================================================
    lines.append("**💆‍♀️ СПА**")

    spa_sessions = [
        b for b in checkins
        if str(b.get("room_id")) == str(SPA_ROOM_ID)
        and b.get("status_id") in ("1", "2", "6", "8")
    ]

    lines.append(f"  Сессий (броней): {len(spa_sessions)}")

    if spa_sessions:
        # Показываем первые 5 с временем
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

    # =============================================================================
    # 4. КАССА
    # =============================================================================
    lines.append("**💰 КАССА**")

    transactions = await get_cashbox_transactions(target_russian, target_russian)

    # Фильтруем транзакции по дате (API багует)
    day_transactions = []
    total_income = 0.0
    total_expense = 0.0

    for tx in transactions:
        tx_date = tx.get("date", "")[:10]
        if tx_date != target_iso:
            continue

        day_transactions.append(tx)
        price = float(tx.get("price", 0))
        if price > 0:
            total_income += price
        else:
            total_expense += abs(price)

    lines.append(f"  Операций: {len(day_transactions)}")
    lines.append(f"  Доход: {int(total_income):,} ₽".replace(",", " "))
    lines.append(f"  Расход: {int(total_expense):,} ₽".replace(",", " "))
    lines.append(f"  Оборот: {int(total_income - total_expense):,} ₽".replace(",", " "))

    # Последние 5 операций
    if day_transactions:
        lines.append("\n  Последние операции:")
        for tx in day_transactions[:5]:
            time_val = tx.get("date", "")[11:16]
            price = float(tx.get("price", 0))
            price_fmt = f"{int(price):,} ₽".replace(",", " ")
            sign = "+" if price > 0 else "-"
            comment = tx.get("comment", "")[:25]
            lines.append(f"    🕒 {time_val} {sign}{price_fmt} | {comment}")

    lines.append("")

    # =============================================================================
    # 5. СЕРТИФИКАТЫ
    # =============================================================================
    lines.append("**🎁 СЕРТИФИКАТЫ**")
    cert_count, cert_total = get_certificates_count_by_date(target_date)
    cert_total_fmt = f"{int(cert_total):,} ₽".replace(",", " ")
    lines.append(f"  Продано: {cert_count} на сумму {cert_total_fmt}")
    lines.append("")

    # =============================================================================
    # 6. ЗАДАЧИ (текущий снимок открытых задач)
    # =============================================================================
    lines.append("**📋 ЗАДАЧИ**")
    open_tasks = get_active_tasks(limit=100)
    lines.append(f"  Открыто: {len(open_tasks)}")

    lines.append("")
    lines.append("---")
    lines.append("_Данные из LitePMS API_")

    return "\n".join(lines)


@router.message(Command("summary"))
async def cmd_summary(message: Message):
    """Сводка за сегодня: загрузка, заезды/выезды, СПА, касса, сертификаты, задачи."""
    import logging
    logger = logging.getLogger(__name__)

    logger.info(f"📊 /summary: запрос от пользователя {message.from_user.id}")

    text = await build_summary_text(date.today())
    await message.answer(text, parse_mode="Markdown")


# Обработка callback от календаря
@router.callback_query(F.data.startswith("sales_"))
async def handle_sales_calendar(callback: types.CallbackQuery):
    """Обрабатывает нажатия на кнопки календаря для /sales."""
    callback_data = callback.data
    
    # Показать календарь заново
    if callback_data == "sales_calendar":
        today = date.today()
        keyboard = create_calendar_keyboard(today.year, today.month)
        await callback.message.edit_text(
            "📅 **Выберите дату для просмотра продаж**\n\n"
            "Используйте кнопки ◀️ ▶️ для навигации по месяцам.",
            parse_mode="Markdown",
            reply_markup=keyboard
        )
    
    # Предыдущий месяц
    elif callback_data.startswith("sales_cal_prev_"):
        _, _, year, month = callback_data.split("_")
        year, month = int(year), int(month)
        month -= 1
        if month < 1:
            month = 12
            year -= 1
        keyboard = create_calendar_keyboard(year, month)
        await callback.message.edit_text(
            f"📅 {calendar.month_name[month]} {year}",
            parse_mode="Markdown",
            reply_markup=keyboard
        )
    
    # Следующий месяц
    elif callback_data.startswith("sales_cal_next_"):
        _, _, year, month = callback_data.split("_")
        year, month = int(year), int(month)
        month += 1
        if month > 12:
            month = 1
            year += 1
        keyboard = create_calendar_keyboard(year, month)
        await callback.message.edit_text(
            f"📅 {calendar.month_name[month]} {year}",
            parse_mode="Markdown",
            reply_markup=keyboard
        )
    
    # Выбор дня
    elif callback_data.startswith("sales_day_"):
        _, _, year, month, day = callback_data.split("_")
        year, month, day = int(year), int(month), int(day)
        target_date = date(year, month, day)
        await show_sales_for_date(callback.message, target_date, edit=True)
    
    # Отмена
    elif callback_data == "sales_cancel":
        await callback.message.edit_text("❌ Выбор даты отменен.")
    
    # noop - ничего не делать
    elif callback_data == "noop":
        await callback.answer()
    
    await callback.answer()


# --- /cash ---
@router.message(Command("cash"))
async def cmd_cash(message: Message):
    user_id = message.from_user.id

    # Проверка прав
    if not can_access_command(user_id, "/cash"):
        await message.answer("❌ У вас нет прав для выполнения этой команды.")
        return

    # Логируем сырое сообщение
    raw_text = message.text
    print(f"[DEBUG] Получена команда: {raw_text}")

    # Разбиваем на 3 части: /cash, тип, сумма и всё остальное — комментарий
    args = message.text.split(maxsplit=2)
    print(f"[DEBUG] args после split(maxsplit=2): {args}")

    if len(args) < 3:
        print(f"[DEBUG] args < 3: len = {len(args)}")
        await message.answer(
            "💰 Создание кассовой операции\n\n"
            "Формат: `/cash [доход/расход] [сумма] [комментарий]`\n\n"
            "Пример: `/cash доход 5000 \"Оплата СПА\"`",
            parse_mode="Markdown"
        )
        return

    op_type = args[1]
    rest = args[2]

    print(f"[DEBUG] op_type: {op_type}")
    print(f"[DEBUG] rest (сумма + комментарий): {rest}")

    # Разбиваем rest на сумму и комментарий
    parts = rest.split(maxsplit=1)
    print(f"[DEBUG] parts после split(maxsplit=1): {parts}")

    if len(parts) < 1:
        await message.answer("❌ Не указана сумма.")
        return

    amount_str = parts[0]
    comment = parts[1] if len(parts) > 1 else ""

    print(f"[DEBUG] amount_str: {amount_str}")
    print(f"[DEBUG] comment: {comment}")

    if op_type.lower() not in ("доход", "расход"):
        await message.answer("❌ Укажите тип: `доход` или `расход`")
        return

    try:
        # Заменяем запятую на точку, если есть
        amount_str = amount_str.replace(",", ".")
        amount = float(amount_str)
        print(f"[DEBUG] amount: {amount}")
    except ValueError:
        print(f"[DEBUG] ValueError при float(amount_str)")
        await message.answer("❌ Сумма должна быть числом (например: 1000.50).")
        return

    # 0 — доход, 1 — расход
    type_id = 0 if op_type.lower() == "доход" else 1

    try:
        result = await add_cashbox_transaction(
            price=amount,
            type=type_id,
            comment=comment
        )

        # Попробуем получить ID операции из результата
        op_id = "неизвестен"
        if "data" in result and isinstance(result["data"], list) and len(result["data"]) > 0:
            op_id = result["data"][0].get("operation_id", "неизвестен")
        elif "data" in result and isinstance(result["data"], dict):
            op_id = result["data"].get("operation_id", "неизвестен")

        await message.answer(f"✅ Операция создана: ID {op_id}, {amount} ₽, '{comment}'")

        # --- ИСПРАВЛЕНИЕ: await внутри async def ---
        # Возвращаем к админ-меню
        from .base import cmd_show_admin_menu
        await cmd_show_admin_menu(message)
        # ------------------------------------------

    except Exception as e:
        await message.answer(f"❌ Ошибка при создании операции: {e}")



