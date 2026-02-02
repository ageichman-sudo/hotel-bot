# bot/api/ollama.py
import aiohttp
import asyncio
import logging
from typing import Dict, Any, Optional

from bot.config import OLLAMA_URL, OLLAMA_MODEL

logger = logging.getLogger(__name__)

async def ask_ollama(
    prompt: str,
    context: str = "",
    model: str = OLLAMA_MODEL,  # ← Используем переменную из .env
    temperature: float = 0.3,
    timeout_seconds: int = 30 
) -> str:
    """
    Отправляет запрос к локальной модели Ollama и возвращает ответ.
    
    Args:
        prompt: Основной вопрос от пользователя
        context: Дополнительный контекст (например, список задач, дата)
        model: Название модели (берётся из .env, если не указано)
        temperature: Температура генерации (0.0–1.0)
        timeout_seconds: Таймаут в секундах
    
    Returns:
        str: Ответ модели или сообщение об ошибке
    """
    full_prompt = f"{context}\n\nВопрос: {prompt}\nОтвет:"
    
    try:
        timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                f"{OLLAMA_URL}/api/generate",  # ← Используем OLLAMA_URL из .env
                json={
                    "model": model,  # ← Используем model из аргумента (по умолчанию из .env)
                    "prompt": full_prompt,
                    "stream": False,
                    "options": {
                        "temperature": temperature,
                        "num_ctx": 2048,
			"language": "ru"
                    }
                }
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get("response", "").strip()
                else:
                    error_text = await resp.text()
                    logger.error(f"Ollama вернул статус {resp.status}: {error_text}")
                    return "❌ Ollama вернул ошибку при генерации ответа."
                    
    except asyncio.TimeoutError:
        return "⚠️ Таймаут: ИИ не ответил вовремя."
    except aiohttp.ClientConnectorError:
        return "⚠️ Ollama не запущен. Выполните в терминале: `ollama serve`"
    except Exception as e:
        logger.error(f"Неожиданная ошибка при вызове Ollama: {e}", exc_info=True)
        return "⚠️ Произошла ошибка при обращении к ИИ."
