# bot/gift/handlers.py
"""
Обработчики команд для работы с подарочными сертификатами
"""
import logging
from datetime import date, timedelta
import sqlite3

from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.types import InputFile

from bot.gift.certificate_generator import CertificateGenerator
from bot.utils.permissions import can_access_command
from bot.config import DB_PATH
from bot.api.litepms import add_certificate_transaction

router = Router()
logger = logging.getLogger(__name__)


# FSM состояния
class CertificateState(StatesGroup):
    waiting_for_name = State()
    waiting_for_appeal = State()  # Новое состояние для выбора обращения
    waiting_for_amount = State()
    waiting_for_client_phone = State()


# =============================================================================
# Инициализация БД
# =============================================================================
def init_gift_db():
    """Инициализирует таблицу подарочных сертификатов."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS gift_certificates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            amount REAL NOT NULL,
            recipient_name TEXT,
            issuer_name TEXT,
            issue_date DATE DEFAULT CURRENT_DATE,
            expiry_date DATE,
            status TEXT DEFAULT 'active',
            used_date DATE,
            booking_id TEXT,
            client_phone TEXT,
            client_email TEXT,
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_gift_code ON gift_certificates(code)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_gift_status ON gift_certificates(status)")

    conn.commit()
    conn.close()


def save_certificate(code: str, amount: int, recipient_name: str, issuer_name: str,
                     expiry_date: date, created_by: int, client_phone: str = None,
                     client_email: str = None) -> int:
    """Сохраняет сертификат в БД."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO gift_certificates
        (code, amount, recipient_name, issuer_name, expiry_date, created_by, client_phone, client_email)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (code, amount, recipient_name, issuer_name, expiry_date.isoformat(),
          created_by, client_phone, client_email))

    cert_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return cert_id


def get_certificate_by_code(code: str) -> dict:
    """Получает сертификат по коду."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM gift_certificates WHERE code = ?", (code,))
    row = cursor.fetchone()
    conn.close()
    
    return dict(row) if row else None


def activate_certificate(code: str, booking_id: str = None) -> bool:
    """Активирует сертификат (помечает как использованный)."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE gift_certificates 
        SET status = 'used', used_date = ?, booking_id = ?
        WHERE code = ? AND status = 'active'
    """, (date.today().isoformat(), booking_id, code))
    
    updated = cursor.rowcount
    conn.commit()
    conn.close()
    
    return updated > 0


def get_certificates_list(status: str = None, limit: int = 20) -> list:
    """Получает список сертификатов."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    if status:
        cursor.execute("""
            SELECT * FROM gift_certificates 
            WHERE status = ? 
            ORDER BY created_at DESC 
            LIMIT ?
        """, (status, limit))
    else:
        cursor.execute("""
            SELECT * FROM gift_certificates 
            ORDER BY created_at DESC 
            LIMIT ?
        """, (limit,))
    
    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def get_certificates_count_by_date(target_date: date) -> tuple:
    """Возвращает (количество, сумма) сертификатов, выданных в указанную дату."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM gift_certificates WHERE issue_date = ?",
        (target_date.isoformat(),)
    )
    count, total = cursor.fetchone()
    conn.close()

    return count, total


# =============================================================================
# Команды
# =============================================================================

@router.message(Command("gift"))
async def cmd_gift_menu(message: types.Message):
    """Меню работы с сертификатами (только для админов)."""
    if not can_access_command(message.from_user.id, "/cash"):
        await message.answer("❌ У вас нет прав для управления сертификатами.")
        return
    
    kb = ReplyKeyboardBuilder()
    kb.button(text="🎁 Создать сертификат")
    kb.button(text="📋 Список сертификатов")
    kb.button(text="🔍 Проверить сертификат")
    kb.button(text="❌ Отмена")
    kb.adjust(2)
    
    await message.answer(
        "🎁 **Управление подарочными сертификатами**\n\n"
        "Выберите действие:\n\n"
        "🎁 Создать сертификат — генерация нового сертификата\n"
        "📋 Список сертификатов — просмотр всех сертификатов\n"
        "🔍 Проверить сертификат — проверка по коду\n"
        "❌ Отмена — выход в главное меню",
        parse_mode="Markdown",
        reply_markup=kb.as_markup(resize_keyboard=True)
    )


@router.message(F.text == "🎁 Создать сертификат")
async def start_create_certificate(message: types.Message, state: FSMContext):
    """Начинает процесс создания сертификата."""
    if not can_access_command(message.from_user.id, "/cash"):
        return
    
    kb = ReplyKeyboardBuilder()
    kb.button(text="❌ Отмена")
    kb.adjust(1)
    
    await state.clear()
    await message.answer(
        "🎁 **Создание подарочного сертификата**\n\n"
        "Введите **имя получателя**:\n"
        "(например: Иванов Иван)",
        parse_mode="Markdown",
        reply_markup=kb.as_markup(resize_keyboard=True)
    )
    await state.set_state(CertificateState.waiting_for_name)


@router.message(CertificateState.waiting_for_name, F.text != "❌ Отмена")
async def process_certificate_name(message: types.Message, state: FSMContext):
    """Обрабатывает имя получателя и запрашивает обращение."""
    await state.update_data(recipient_name=message.text.strip())

    # Выбор обращения
    kb = ReplyKeyboardBuilder()
    kb.button(text="🎁 Ты стал обладателем")
    kb.button(text="🎁 Ты стала обладательницей")
    kb.button(text="🎁 Вы стали обладателями")
    kb.button(text="💬 Свой вариант")
    kb.button(text="❌ Отмена")
    kb.adjust(2)

    await message.answer(
        "📝 Выберите **обращение**:\n\n"
        "Это будет написано на сертификате после имени:",
        parse_mode="Markdown",
        reply_markup=kb.as_markup(resize_keyboard=True)
    )
    await state.set_state(CertificateState.waiting_for_appeal)


@router.message(CertificateState.waiting_for_appeal, F.text == "💬 Свой вариант")
async def certificate_custom_appeal(message: types.Message, state: FSMContext):
    """Запрашивает свой вариант обращения."""
    kb = ReplyKeyboardBuilder()
    kb.button(text="❌ Отмена")
    kb.adjust(1)

    await message.answer(
        "Введите свой вариант обращения:\n"
        "(например: «Поздравляем! Вы обладатель»)",
        reply_markup=kb.as_markup(resize_keyboard=True)
    )


@router.message(CertificateState.waiting_for_appeal, F.text != "❌ Отмена")
async def process_certificate_appeal(message: types.Message, state: FSMContext):
    """Обрабатывает выбранное обращение и запрашивает сумму."""
    text = message.text.strip()
    
    # Убираем эмодзи из текста, если это стандартный вариант
    appeal_map = {
        "🎁 Ты стал обладателем": "Ты стал обладателем",
        "🎁 Ты стала обладательницей": "Ты стала обладательницей",
        "🎁 Вы стали обладателями": "Вы стали обладателями"
    }
    
    appeal = appeal_map.get(text, text)
    await state.update_data(appeal=appeal)

    kb = ReplyKeyboardBuilder()
    kb.button(text="❌ Отмена")
    kb.adjust(1)

    await message.answer(
        "💰 Введите **сумму сертификата** (числом, например: 5000):\n\n"
        "Минимальная сумма: 500 ₽",
        parse_mode="Markdown",
        reply_markup=kb.as_markup(resize_keyboard=True)
    )
    await state.set_state(CertificateState.waiting_for_amount)


@router.message(CertificateState.waiting_for_amount, F.text != "❌ Отмена")
async def process_certificate_amount(message: types.Message, state: FSMContext):
    """Обрабатывает сумму сертификата и создаёт сертификат."""
    text = message.text.strip()

    # Пробуем распарсить сумму (с ₽ или без)
    text = text.replace("₽", "").replace("руб", "").replace(" ", "").strip()

    try:
        amount = int(text)
        if amount < 500:
            await message.answer("❌ Минимальная сумма: 500 ₽. Введите другую сумму:")
            return

        # Получаем данные из состояния
        data = await state.get_data()
        recipient_name = data.get('recipient_name', 'Гость')
        appeal = data.get('appeal', 'Ты стал обладателем')
        expiry_days = 365  # По умолчанию 1 год

        # Генерируем сертификат
        gen = CertificateGenerator()
        output_path, code = gen.create_certificate(
            recipient_name=recipient_name,
            amount=amount,
            expiry_days=expiry_days,
            issuer_name="Глэмпинг Холмы",
            appeal=appeal
        )

        # Сохраняем в БД
        expiry_date = date.today() + timedelta(days=expiry_days)
        cert_id = save_certificate(
            code=code,
            amount=amount,
            recipient_name=recipient_name,
            issuer_name="Глэмпинг Холмы",
            expiry_date=expiry_date,
            created_by=message.from_user.id
        )

        # Добавляем операцию в кассу LitePMS
        try:
            comment = f"Сертификат {code}, Получатель: {recipient_name}"
            await add_certificate_transaction(
                price=amount,
                comment=comment
            )
            logger.info(f"✅ Кассовая операция для сертификата {code} добавлена в LitePMS")
        except Exception as e:
            logger.error(f"❌ Ошибка добавления в кассу LitePMS: {e}")

        # Отправляем сертификат
        caption = (
            f"🎁 **Подарочный сертификат создан!**\n\n"
            f"👤 Получатель: {recipient_name}\n"
            f"💰 Номинал: {amount:,} ₽\n".replace(",", " ") +
            f"📅 Действителен до: {expiry_date.strftime('%d.%m.%Y')}\n"
            f"🔑 Код активации: `{code}`\n\n"
            f"ID в базе: #{cert_id}\n\n"
            f"✅ Операция в кассе LitePMS проведена\n\n"
            f"Отправьте этот код гостю для активации."
        )
        await message.answer_photo(
            photo=InputFile(output_path),
            caption=caption,
            parse_mode="Markdown"
        )
        
        # Кнопка "В меню"
        kb = ReplyKeyboardBuilder()
        kb.button(text="🏠 В главное меню")
        await message.answer(
            "✅ Сертификат успешно создан!\n\n"
            "Что делаем дальше?",
            reply_markup=kb.as_markup(resize_keyboard=True)
        )

        await state.clear()

    except ValueError:
        await message.answer("❌ Введите корректную сумму числом:")
    except Exception as e:
        logger.error(f"Ошибка создания сертификата: {e}", exc_info=True)
        await message.answer(f"❌ Ошибка при создании сертификата: {e}")
        await state.clear()


@router.message(F.text == "🔍 Проверить сертификат")
async def check_certificate_command(message: types.Message, state: FSMContext):
    """Проверка сертификата по коду."""
    if not can_access_command(message.from_user.id, "/cash"):
        return
    
    kb = ReplyKeyboardBuilder()
    kb.button(text="❌ Отмена")
    kb.adjust(1)
    
    await message.answer(
        "🔍 **Проверка сертификата**\n\n"
        "Введите **код активации** (6 символов):\n"
        "(например: A7B9C2)",
        parse_mode="Markdown",
        reply_markup=kb.as_markup(resize_keyboard=True)
    )
    await state.set_state(CertificateState.waiting_for_client_phone)


@router.message(CertificateState.waiting_for_client_phone, F.text != "❌ Отмена")
async def process_check_certificate(message: types.Message, state: FSMContext):
    """Проверяет сертификат по коду."""
    code = message.text.strip().upper()
    
    cert = get_certificate_by_code(code)
    
    if not cert:
        await message.answer(f"❌ Сертификат с кодом `{code}` не найден.", parse_mode="Markdown")
        await state.clear()
        return
    
    # Статус
    status_emoji = {"active": "✅", "used": "✔️", "expired": "⏰", "cancelled": "❌"}
    status_names = {
        "active": "Активен",
        "used": "Использован",
        "expired": "Истек срок",
        "cancelled": "Аннулирован"
    }
    
    status_text = status_names.get(cert['status'], cert['status'])
    emoji = status_emoji.get(cert['status'], "❓")
    
    response = (
        f"🎁 **Сертификат: {code}**\n\n"
        f"Статус: {emoji} {status_text}\n\n"
        f"👤 Получатель: {cert['recipient_name'] or 'Не указан'}\n"
        f"💰 Номинал: {int(cert['amount']):,} ₽\n".replace(",", " ") +
        f"📅 Выдан: {cert['issue_date']}\n"
        f"⏰ Действителен до: {cert['expiry_date']}\n"
    )
    
    if cert['status'] == 'used':
        response += f"✅ Использован: {cert['used_date']}\n"
        if cert['booking_id']:
            response += f"🏨 Бронирование: #{cert['booking_id']}\n"
    
    await message.answer(response, parse_mode="Markdown")
    await state.clear()


@router.message(F.text == "📋 Список сертификатов")
async def list_certificates(message: types.Message):
    """Показывает список сертификатов."""
    if not can_access_command(message.from_user.id, "/cash"):
        return
    
    certs = get_certificates_list(limit=10)
    
    if not certs:
        await message.answer("📭 Нет сертификатов.")
        return
    
    lines = ["🎁 **Последние сертификаты:**\n"]
    
    for cert in certs:
        status_emoji = {"active": "✅", "used": "✔️", "expired": "⏰", "cancelled": "❌"}
        emoji = status_emoji.get(cert['status'], "❓")
        
        lines.append(
            f"{emoji} `{cert['code']}` — {int(cert['amount']):,} ₽\n".replace(",", " ") +
            f"   {cert['recipient_name'] or 'Без имени'} | {cert['status']}\n"
        )
    
    lines.append("\n_Показано 10 последних сертификатов_")
    
    await message.answer("\n".join(lines), parse_mode="Markdown")


@router.message(F.text == "❌ Отмена")
async def cancel_certificate(message: types.Message, state: FSMContext):
    """Отменяет создание сертификата."""
    await state.clear()
    await message.answer("↩️ Операция отменена.")
    
    # Возврат к меню сертификатов
    await cmd_gift_menu(message)
