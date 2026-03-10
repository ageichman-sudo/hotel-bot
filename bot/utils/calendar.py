# bot/utils/calendar.py
"""
Календарь для выбора даты в Telegram и MAX
"""
import calendar
from datetime import date
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def create_telegram_calendar(year: int, month: int) -> InlineKeyboardMarkup:
    """
    Создает inline-клавиатуру с календарем на месяц для Telegram.
    
    Args:
        year: Год
        month: Месяц (1-12)
    
    Returns:
        InlineKeyboardMarkup: Клавиатура с календарем
    """
    cal = calendar.monthcalendar(year, month)
    month_name = calendar.month_name[month]
    
    keyboard = []
    
    # Заголовок с навигацией
    header = [
        InlineKeyboardButton(text="◀️", callback_data=f"sales_cal_prev_{year}_{month}"),
        InlineKeyboardButton(text=f"{month_name} {year}", callback_data="noop"),
        InlineKeyboardButton(text="▶️", callback_data=f"sales_cal_next_{year}_{month}")
    ]
    keyboard.append(header)
    
    # Дни недели
    weekdays = [InlineKeyboardButton(text=d, callback_data="noop") for d in ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]]
    keyboard.append(weekdays)
    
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


def create_telegram_calendar_single_button(text: str, callback: str) -> InlineKeyboardMarkup:
    """Создает клавиатуру с одной кнопкой."""
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=text, callback_data=callback)]],
        resize_keyboard=True
    )
