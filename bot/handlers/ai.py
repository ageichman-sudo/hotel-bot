# bot/handlers/ai.py
from aiogram import Router, types
from aiogram.filters import Command

from bot.config import USE_LOCAL_AI, FAQ_PATH
from bot.utils.permissions import get_user_role
from bot.rag.search import rag_ask_ollama

router = Router()

@router.message(Command("ask"))
async def cmd_ask(message: types.Message):
    """Обрабатывает команду /ask и отвечает с помощью ИИ."""

    # --- Проверка прав через get_user_role ---
    user_id = message.from_user.id
    user_role = get_user_role(user_id)

    if not user_role:
        await message.answer("❌ У вас нет доступа к этой команде.")
        return
    # -----------------------------------------

    if not USE_LOCAL_AI:
        await message.answer("❌ ИИ отключён администратором.")
        return

    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Пример: `/ask Кто убирает СПА сегодня?`", parse_mode="Markdown")
        return

    user_question = args[1].strip()

    # Формируем контекст (можно расширить)
    context = f"Сегодня {message.date.strftime('%d.%m.%Y')}."

    try:
        answer = await rag_ask_ollama(user_question, context)
        await message.answer(answer, parse_mode="Markdown")
    except Exception as e:
        await message.answer(f"❌ Ошибка при обращении к ИИ: {e}")
