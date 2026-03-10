# bot/handlers/passport.py
import logging
from typing import Dict, Optional

from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.utils.keyboard import ReplyKeyboardBuilder

from bot.utils.passport_ocr import RussianPassportOCR
from bot.api.litepms import _request
from bot.utils.permissions import can_access_command

router = Router()
logger = logging.getLogger(__name__)

# Глобальный экземпляр OCR (singleton для переиспользования модели)
_ocr_instance: Optional[RussianPassportOCR] = None


def get_ocr_instance() -> RussianPassportOCR:
    """Возвращает singleton экземпляр OCR."""
    global _ocr_instance
    if _ocr_instance is None:
        _ocr_instance = RussianPassportOCR(use_gpu=False)  # GPU=False для CPU
    return _ocr_instance


class PassportScanState(StatesGroup):
    """Состояния FSM для сканирования паспорта."""
    waiting_for_photo = State()
    confirm_data = State()
    editing_field = State()


# --- /passport ---
@router.message(Command("passport"))
async def cmd_passport(message: Message, state: FSMContext):
    """
    Запуск сканирования паспорта.
    
    Использование: /passport <booking_id>
    """
    # Проверка прав доступа
    if not can_access_command(message.from_user.id, "/passport"):
        await message.answer("❌ У вас нет прав для выполнения этой команды.")
        logger.warning(f"Пользователь {message.from_user.id} попытался выполнить /passport без прав.")
        return
    
    args = message.text.split(maxsplit=1)
    
    if len(args) < 2:
        await message.answer(
            "📄 **Сканирование паспорта**\n\n"
            "Использование: `/passport <ID бронирования>`\n\n"
            "Пример: `/passport 12345`\n\n"
            "После команды отправьте фото разворота паспорта.",
            parse_mode="Markdown"
        )
        return
    
    booking_id = args[1].strip()
    
    if not booking_id.isdigit():
        await message.answer("❌ ID бронирования должен быть числом.")
        return
    
    await state.update_data({"booking_id": booking_id})
    
    kb = ReplyKeyboardBuilder()
    kb.button(text="❌ Отмена")
    kb.adjust(1)
    
    await message.answer(
        "📸 **Отправьте фото главной страницы паспорта**\n\n"
        "📋 Требования к фото:\n"
        "• Хорошее освещение\n"
        "• Без бликов и теней\n"
        "• Весь разворот в кадре\n"
        "• Текст читаем\n\n"
        "Нажмите '❌ Отмена' для отмены.",
        reply_markup=kb.as_markup(resize_keyboard=True),
        parse_mode="Markdown"
    )
    await state.set_state(PassportScanState.waiting_for_photo)


# --- Отмена сканирования ---
@router.message(PassportScanState.waiting_for_photo, F.text == "❌ Отмена")
async def cancel_passport_scan(message: Message, state: FSMContext):
    """Отменяет сканирование паспорта."""
    await state.clear()
    await message.answer("↩️ Сканирование паспорта отменено.")
    
    # Возврат к админ-меню
    from bot.handlers.base import cmd_show_admin_menu
    await cmd_show_admin_menu(message)


# --- Обработка фото ---
@router.message(PassportScanState.waiting_for_photo, F.photo)
async def process_passport_photo(message: Message, state: FSMContext):
    """Обрабатывает фото паспорта через RussianDocsOCR."""
    
    progress_msg = await message.answer(
        "⏳ **Загрузка и обработка...**\n\n"
        "Это может занять 10-30 секунд.",
        parse_mode="Markdown"
    )
    
    try:
        # Скачивание фото (максимальное качество)
        photo = message.photo[-1]
        file = await message.bot.get_file(photo.file_id)
        photo_bytes = await message.bot.download_file(file.file_path)
        photo_data = photo_bytes.read()
        
        await progress_msg.edit_text(
            "⏳ **Распознавание текста...**",
            parse_mode="Markdown"
        )
        
        # Вызов OCR
        ocr = get_ocr_instance()
        data = await ocr.extract_from_photo(photo_data)
        
        if "error" in data:
            await progress_msg.edit_text(
                f"❌ **Ошибка распознавания:**\n{data['error']}\n\n"
                "Попробуйте сделать фото лучшего качества.",
                parse_mode="Markdown"
            )
            await state.clear()
            return
        
        # Сохранение данных
        await state.update_data({"passport_data": data})
        
        # Формирование превью
        preview = _format_passport_preview(data)
        
        kb = ReplyKeyboardBuilder()
        kb.button(text="✅ Подтвердить")
        kb.button(text="✏️ Изменить")
        kb.button(text="❌ Отмена")
        kb.adjust(2)
        
        await progress_msg.edit_text(
            preview,
            reply_markup=kb.as_markup(resize_keyboard=True),
            parse_mode="Markdown"
        )
        await state.set_state(PassportScanState.confirm_data)
        
    except Exception as e:
        logger.error(f"Ошибка обработки фото: {e}", exc_info=True)
        await progress_msg.edit_text(
            f"❌ **Произошла ошибка:**\n{str(e)}",
            parse_mode="Markdown"
        )
        await state.clear()


# --- Подтверждение данных ---
@router.message(PassportScanState.confirm_data, F.text == "✅ Подтвердить")
async def confirm_passport_data(message: Message, state: FSMContext):
    """Подтверждает и отправляет данные в Lite PMS."""
    user_data = await state.get_data()
    booking_id = user_data.get("booking_id")
    passport_data = user_data.get("passport_data")
    
    if not booking_id or not passport_data:
        await message.answer("❌ Ошибка: данные не найдены. Начните сначала.")
        await state.clear()
        return
    
    progress_msg = await message.answer("⏳ **Обновление данных в Lite PMS...**")
    
    try:
        # Формирование запроса к API
        update_params = {"id": booking_id}
        
        # Маппинг полей
        field_mapping = {
            "surname": "client_surname",
            "name": "client_name",
            "patronymic": "client_middlename",
            "birth_date": ("client_birthday", lambda x: x.replace(".", "-")),
            "gender": ("client_gender", lambda x: x),
            "series": "client_doc_series",
            "number": "client_doc_code",
            "issue_date": ("client_doc_when", lambda x: x.replace(".", "-")),
            "issue_by": "client_doc_where",
        }
        
        for ocr_field, api_field in field_mapping.items():
            if ocr_field in passport_data:
                value = passport_data[ocr_field]
                if isinstance(api_field, tuple):
                    api_field, converter = api_field
                    value = converter(value)
                update_params[api_field] = value
        
        logger.info(f"Обновление бронирования {booking_id}: {update_params}")
        
        # Вызов API
        result = await _request("updateBooking", update_params, use_post=True)
        
        if result.get("success") == "true":
            await progress_msg.edit_text(
                "✅ **Данные паспорта успешно обновлены!**\n\n"
                f"ID бронирования: `{booking_id}`",
                parse_mode="Markdown"
            )
        else:
            error_msg = result.get("data", "Неизвестная ошибка")
            await progress_msg.edit_text(
                f"❌ Ошибка обновления: {error_msg}",
                parse_mode="Markdown"
            )
        
    except Exception as e:
        logger.error(f"Ошибка обновления в Lite PMS: {e}", exc_info=True)
        await progress_msg.edit_text(
            f"❌ Ошибка: {e}",
            parse_mode="Markdown"
        )
    
    await state.clear()
    
    # Возврат к админ-меню
    from bot.handlers.base import cmd_show_admin_menu
    await cmd_show_admin_menu(message)


# --- Отмена на этапе подтверждения ---
@router.message(PassportScanState.confirm_data, F.text == "❌ Отмена")
async def cancel_confirm_data(message: Message, state: FSMContext):
    """Отменяет подтверждение данных."""
    await state.clear()
    await message.answer("↩️ Отмена. Сканирование паспорта отменено.")
    from bot.handlers.base import cmd_show_admin_menu
    await cmd_show_admin_menu(message)


# --- Редактирование полей ---
@router.message(PassportScanState.confirm_data, F.text == "✏️ Изменить")
async def edit_passport_data(message: Message, state: FSMContext):
    """Позволяет вручную исправить распознанные данные."""
    user_data = await state.get_data()
    passport_data = user_data.get("passport_data", {})
    
    kb = ReplyKeyboardBuilder()
    fields_to_edit = [
        ("👤 Фамилия", "surname"),
        ("👤 Имя", "name"),
        ("👤 Отчество", "patronymic"),
        ("🎂 Дата рождения", "birth_date"),
        ("🔢 Серия", "series"),
        ("🔢 Номер", "number"),
        ("📅 Дата выдачи", "issue_date"),
        ("🏢 Код подразделения", "code"),
    ]
    
    for label, field in fields_to_edit:
        kb.button(text=f"{label}")
    
    kb.button(text="✅ Готово")
    kb.button(text="❌ Отмена")
    kb.adjust(3)
    
    # Текущие значения для отображения
    current_values = []
    for _, field in fields_to_edit:
        value = passport_data.get(field, "?")
        current_values.append(f"{field}: {value}")
    
    await message.answer(
        "✏️ **Выберите поле для редактирования:**\n\n"
        "Текущие значения:\n" + "\n".join(current_values),
        reply_markup=kb.as_markup(resize_keyboard=True),
        parse_mode="Markdown"
    )
    await state.set_state(PassportScanState.editing_field)


# --- Обработка выбора поля для редактирования ---
@router.message(PassportScanState.editing_field, F.text.startswith("✅"))
async def finish_editing(message: Message, state: FSMContext):
    """Завершает редактирование и возвращает к подтверждению."""
    user_data = await state.get_data()
    passport_data = user_data.get("passport_data", {})
    
    preview = _format_passport_preview(passport_data)
    
    kb = ReplyKeyboardBuilder()
    kb.button(text="✅ Подтвердить")
    kb.button(text="✏️ Изменить")
    kb.button(text="❌ Отмена")
    kb.adjust(2)
    
    await message.answer(
        preview,
        reply_markup=kb.as_markup(resize_keyboard=True),
        parse_mode="Markdown"
    )
    await state.set_state(PassportScanState.confirm_data)


@router.message(PassportScanState.editing_field, F.text == "❌ Отмена")
async def cancel_editing(message: Message, state: FSMContext):
    """Отменяет редактирование."""
    await state.clear()
    await message.answer("↩️ Отмена. Сканирование паспорта отменено.")
    from bot.handlers.base import cmd_show_admin_menu
    await cmd_show_admin_menu(message)


@router.message(PassportScanState.editing_field)
async def process_field_edit(message: Message, state: FSMContext):
    """Обрабатывает ввод нового значения для поля."""
    user_data = await state.get_data()
    passport_data = user_data.get("passport_data", {})
    
    # Определяем, какое поле редактируем по тексту кнопки
    field_mapping = {
        "👤 Фамилия": "surname",
        "👤 Имя": "name",
        "👤 Отчество": "patronymic",
        "🎂 Дата рождения": "birth_date",
        "🔢 Серия": "series",
        "🔢 Номер": "number",
        "📅 Дата выдачи": "issue_date",
        "🏢 Код подразделения": "code",
    }
    
    # Ищем предыдущее сообщение (кнопку поля)
    # В aiogram 3.x нужно хранить состояние отдельно
    # Для простоты — просим пользователя указать поле в сообщении
    
    # Простой вариант: сохраняем имя поля в state
    editing_state = user_data.get("editing_field")
    
    if not editing_state:
        # Если поле не выбрано, просим выбрать
        await message.answer(
            "❌ Сначала выберите поле из списка для редактирования."
        )
        return
    
    # Обновляем значение
    new_value = message.text.strip()
    passport_data[editing_state] = new_value
    await state.update_data({"passport_data": passport_data, "editing_field": None})
    
    await message.answer(f"✅ Поле '{editing_state}' обновлено: {new_value}")
    
    # Возвращаем к выбору поля
    await edit_passport_data(message, state)


# --- Хендлер для выбора поля ---
@router.message(PassportScanState.editing_field, F.text.contains("👤") | F.text.contains("🎂") | F.text.contains("🔢") | F.text.contains("📅") | F.text.contains("🏢"))
async def select_field_to_edit(message: Message, state: FSMContext):
    """Сохраняет выбранное поле для редактирования."""
    field_mapping = {
        "👤 Фамилия": "surname",
        "👤 Имя": "name",
        "👤 Отчество": "patronymic",
        "🎂 Дата рождения": "birth_date",
        "🔢 Серия": "series",
        "🔢 Номер": "number",
        "📅 Дата выдачи": "issue_date",
        "🏢 Код подразделения": "code",
    }
    
    selected_field = None
    for label, field in field_mapping.items():
        if label in message.text:
            selected_field = field
            break
    
    if not selected_field:
        return  # Не наше поле
    
    await state.update_data({"editing_field": selected_field})
    
    current_value = (await state.get_data()).get("passport_data", {}).get(selected_field, "?")
    
    await message.answer(
        f"✏️ Введите новое значение для поля '{selected_field}':\n\n"
        f"Текущее значение: {current_value}\n\n"
        "Или нажмите '❌ Отмена' для отмены.",
        reply_markup=types.ReplyKeyboardRemove()
    )


def _format_passport_preview(data: Dict[str, str]) -> str:
    """Форматирует превью распознанных данных."""
    lines = ["📋 **Распознанные данные паспорта:**\n"]
    
    fields = [
        ("🔢 Серия/номер", f"{data.get('series', '?')} {data.get('number', '?')}"),
        ("👤 Фамилия", data.get('surname', '?')),
        ("👤 Имя", data.get('name', '?')),
        ("👤 Отчество", data.get('patronymic', '?')),
        ("🎂 Дата рождения", data.get('birth_date', '?')),
        ("⚤ Пол", "М" if data.get('gender') == '1' else "Ж" if data.get('gender') == '2' else "?"),
        ("📅 Дата выдачи", data.get('issue_date', '?')),
        ("🏢 Код подразделения", data.get('code', '?')),
    ]
    
    for label, value in fields:
        if value and value != '?':
            lines.append(f"{label}: `{value}`")
    
    lines.append("\nПроверьте данные перед отправкой!")
    
    return "\n".join(lines)
