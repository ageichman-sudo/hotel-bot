# max_webhook.py
"""
FastAPI сервер для обработки webhook от MAX Messenger
Используется в production вместо Long Polling
"""
import asyncio
import logging
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
import uvicorn

from bot.config import MAX_API_TOKEN
from bot.api.max import MaxMessage, get_max_client, close_max_client
from bot.handlers.max_messages import get_max_handler

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="MAX Messenger Webhook")

# Глобальная очередь для обработки событий
event_queue = asyncio.Queue()


@app.on_event("startup")
async def startup_event():
    """Инициализация при запуске."""
    if not MAX_API_TOKEN:
        logger.error("❌ MAX_API_TOKEN не задан!")
        raise RuntimeError("MAX_API_TOKEN не задан в .env")

    # Инициализация клиента
    client = get_max_client()
    if client:
        logger.info("✅ MAX клиент инициализирован")

    # Запуск обработчика очереди
    asyncio.create_task(process_event_queue())
    logger.info("✅ Обработчик очереди запущен")


@app.on_event("shutdown")
async def shutdown_event():
    """Очистка при завершении."""
    logger.info("🛑 Закрытие MAX клиента...")
    await close_max_client()


async def process_event_queue():
    """Фоновая задача обработки событий из очереди."""
    handler = get_max_handler()

    while True:
        try:
            # Ждём событие из очереди
            update = await event_queue.get()

            # Преобразуем в MaxMessage
            message = MaxMessage.from_api_response(update)

            # Обрабатываем сообщение
            await handler.handle_message(message)

            event_queue.task_done()

        except Exception as e:
            logger.error(f"Ошибка обработки события: {e}", exc_info=True)


@app.post("/max/webhook")
async def max_webhook(request: Request):
    """
    Webhook для получения событий от MAX Messenger.

    MAX API отправляет POST запросы с событиями на этот эндпоинт.
    """
    try:
        body = await request.json()
        logger.debug(f"📨 Webhook событие: {body}")

        # Проверяем формат события
        if not isinstance(body, dict):
            raise HTTPException(status_code=400, detail="Ожидается JSON объект")

        # Добавляем событие в очередь для обработки
        await event_queue.put(body)

        # Возвращаем успех сразу (MAX требует быстрый ответ)
        return JSONResponse(content={"status": "ok"}, status_code=200)

    except Exception as e:
        logger.error(f"Ошибка webhook: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Ошибка обработки: {str(e)}")


@app.get("/health")
async def health_check():
    """Проверка здоровья сервера."""
    return {"status": "healthy", "service": "max-webhook"}


@app.get("/max/info")
async def max_info():
    """Получает информацию о боте MAX."""
    client = get_max_client()
    if not client:
        raise HTTPException(status_code=503, detail="MAX клиент не инициализирован")

    info = await client.get_bot_info()

    if "error" in info:
        raise HTTPException(status_code=500, detail=f"Ошибка MAX API: {info['error']}")

    return info


@app.post("/max/webhook/set")
async def set_webhook(webhook_url: str):
    """
    Устанавливает webhook в MAX API.

    Пример: POST /max/webhook/set?webhook_url=https://your-domain.com/max/webhook
    """
    client = get_max_client()
    if not client:
        raise HTTPException(status_code=503, detail="MAX клиент не инициализирован")

    result = await client.set_webhook(webhook_url)

    if "error" in result:
        raise HTTPException(status_code=500, detail=f"Ошибка MAX API: {result['error']}")

    return {"status": "ok", "webhook_url": webhook_url}


@app.delete("/max/webhook")
async def delete_webhook():
    """Удаляет webhook из MAX API."""
    client = get_max_client()
    if not client:
        raise HTTPException(status_code=503, detail="MAX клиент не инициализирован")

    result = await client.delete_webhook()

    if "error" in result:
        raise HTTPException(status_code=500, detail=f"Ошибка MAX API: {result['error']}")

    return {"status": "ok"}


@app.get("/max/webhook/info")
async def get_webhook_info():
    """Получает информацию о текущем webhook."""
    client = get_max_client()
    if not client:
        raise HTTPException(status_code=503, detail="MAX клиент не инициализирован")

    info = await client.get_webhook_info()

    if "error" in info:
        raise HTTPException(status_code=500, detail=f"Ошибка MAX API: {info['error']}")

    return info


if __name__ == "__main__":
    # Запуск сервера
    uvicorn.run(
        "max_webhook:app",
        host="0.0.0.0",
        port=8080,
        reload=True,
        log_level="info"
    )
