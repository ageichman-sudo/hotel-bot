# bot/api/max.py
"""
MAX Messenger API Client
Документация: https://dev.max.ru/docs-api
"""
import aiohttp
import logging
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field

from bot.config import MAX_API_TOKEN, MAX_API_URL

logger = logging.getLogger(__name__)

# Базовый URL API MAX
BASE_URL = MAX_API_URL or "https://platform-api.max.ru"


@dataclass
class MaxMessage:
    """Представление сообщения из MAX."""
    message_id: str
    chat_id: str
    from_user_id: str
    from_user_name: Optional[str] = None
    text: Optional[str] = None
    timestamp: Optional[str] = None
    callback_data: Optional[str] = None
    attachments: List[Dict] = field(default_factory=list)

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> "MaxMessage":
        """Создаёт объект сообщения из ответа API."""
        sender = data.get("sender", {})
        return cls(
            message_id=str(data.get("id", "")),
            chat_id=str(data.get("chat_id", "")),
            from_user_id=str(sender.get("id", "")),
            from_user_name=sender.get("name"),
            text=data.get("text"),
            timestamp=data.get("timestamp"),
            callback_data=data.get("callback_data"),
            attachments=data.get("attachments", [])
        )


class MaxAPIClient:
    """Клиент для работы с MAX API."""

    def __init__(self, token: str):
        self.token = token
        self.session: Optional[aiohttp.ClientSession] = None
        self.headers = {
            "Authorization": self.token,
            "Content-Type": "application/json"
        }

    async def get_session(self) -> aiohttp.ClientSession:
        """Возвращает или создаёт HTTP сессию."""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(headers=self.headers)
            logger.debug("🌐 Создана новая aiohttp.ClientSession для MAX API")
        return self.session

    async def close(self):
        """Закрывает HTTP сессию."""
        if self.session and not self.session.closed:
            await self.session.close()
            logger.info("🔒 Сессия MAX API закрыта")

    async def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Универсальная функция для HTTP запросов к MAX API."""
        url = f"{BASE_URL}{endpoint}"
        session = await self.get_session()

        try:
            async with session.request(
                method,
                url,
                params=params,
                json=json_data
            ) as resp:
                logger.debug(f"{method} {url} -> {resp.status}")

                if resp.status == 401:
                    logger.error("❌ Ошибка аутентификации MAX API (401). Проверьте токен.")
                    return {"error": "Unauthorized", "status": 401}

                if resp.status == 429:
                    logger.warning("⚠️ Превышен лимит запросов (429). Ждём...")
                    await asyncio.sleep(1)
                    return await self._request(method, endpoint, params, json_data)

                if resp.status not in (200, 201):
                    error_text = await resp.text()
                    logger.error(f"Ошибка MAX API {resp.status}: {error_text}")
                    return {"error": error_text, "status": resp.status}

                return await resp.json()

        except aiohttp.ClientError as e:
            logger.error(f"Сетевая ошибка MAX API: {e}")
            return {"error": str(e), "status": 0}
        except Exception as e:
            logger.error(f"Неожиданная ошибка MAX API: {e}", exc_info=True)
            return {"error": str(e), "status": 0}

    # --- Методы API ---

    async def get_bot_info(self) -> Dict[str, Any]:
        """Получает информацию о боте."""
        return await self._request("GET", "/me")

    async def send_message(
        self,
        chat_id: str,
        text: str,
        format_type: str = "markdown",
        keyboard: Optional[List[List[Dict]]] = None,
        reply_to_message_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Отправляет текстовое сообщение.

        Args:
            chat_id: ID чата для отправки
            text: Текст сообщения
            format_type: "markdown" или "html"
            keyboard: Inline-клавиатура (список рядов кнопок)
            reply_to_message_id: ID сообщения для ответа
        """
        payload = {
            "chat_id": chat_id,
            "text": text,
            "format": format_type
        }

        if keyboard:
            payload["keyboard"] = {"inline_keyboard": keyboard}

        if reply_to_message_id:
            payload["reply_to_message_id"] = reply_to_message_id

        return await self._request("POST", "/messages", json_data=payload)

    async def send_photo(
        self,
        chat_id: str,
        photo_url: str,
        caption: Optional[str] = None,
        format_type: str = "markdown"
    ) -> Dict[str, Any]:
        """Отправляет фото."""
        payload = {
            "chat_id": chat_id,
            "photo_url": photo_url
        }

        if caption:
            payload["caption"] = caption
            payload["format"] = format_type

        return await self._request("POST", "/messages/photo", json_data=payload)

    async def get_updates(
        self,
        timeout: int = 30
    ) -> List[Dict[str, Any]]:
        """
        Получает обновления (Long Polling).

        Args:
            timeout: Таймаут в секундах (макс. 30)
        """
        params = {"timeout": timeout}
        return await self._request("GET", "/subscriptions/updates", params=params)

    async def set_webhook(self, webhook_url: str) -> Dict[str, Any]:
        """
        Устанавливает webhook для получения обновлений.

        Args:
            webhook_url: HTTPS URL для получения событий
        """
        return await self._request("POST", "/subscriptions", json_data={
            "webhook_url": webhook_url,
            "type": "webhook"
        })

    async def delete_webhook(self) -> Dict[str, Any]:
        """Удаляет webhook."""
        return await self._request("DELETE", "/subscriptions")

    async def get_webhook_info(self) -> Dict[str, Any]:
        """Получает информацию о webhook."""
        return await self._request("GET", "/subscriptions")

    async def edit_message(
        self,
        message_id: str,
        text: Optional[str] = None,
        keyboard: Optional[List[List[Dict]]] = None
    ) -> Dict[str, Any]:
        """Редактирует сообщение."""
        payload = {}
        if text:
            payload["text"] = text
        if keyboard:
            payload["keyboard"] = {"inline_keyboard": keyboard}

        return await self._request("PUT", f"/messages/{message_id}", json_data=payload)

    async def delete_message(self, message_id: str) -> Dict[str, Any]:
        """Удаляет сообщение."""
        return await self._request("DELETE", f"/messages/{message_id}")

    async def get_chat(self, chat_id: str) -> Dict[str, Any]:
        """Получает информацию о чате."""
        return await self._request("GET", f"/chats/{chat_id}")

    async def leave_chat(self, chat_id: str) -> Dict[str, Any]:
        """Покидает чат."""
        return await self._request("DELETE", f"/chats/{chat_id}/members/me")


# Глобальный клиент (singleton)
_max_client: Optional[MaxAPIClient] = None


def get_max_client() -> Optional[MaxAPIClient]:
    """Возвращает глобальный клиент MAX API."""
    global _max_client
    if _max_client is None and MAX_API_TOKEN:
        _max_client = MaxAPIClient(MAX_API_TOKEN)
        logger.info("✅ MAX API клиент инициализирован")
    return _max_client


async def close_max_client():
    """Закрывает глобальный клиент MAX API."""
    global _max_client
    if _max_client:
        await _max_client.close()
        _max_client = None
