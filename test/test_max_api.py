# -*- coding: utf-8 -*-
import asyncio
import sys
from bot.api.max import get_max_client, close_max_client

# Включаем поддержку UTF-8 для Windows консоли
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

async def test_max_api():
    """Тестирование MAX API."""
    print("[TEST] Тестирование MAX API...")
    
    client = get_max_client()
    if not client:
        print("[ERROR] MAX клиент не инициализирован")
        return
    
    # Тест 1: Информация о боте
    print("\n[INFO] Получение информации о боте...")
    info = await client.get_bot_info()
    print(f"Ответ: {info}")
    
    if "error" in info:
        print(f"[ERROR] Ошибка: {info['error']}")
    else:
        print("[OK] Бот MAX доступен!")
    
    # Тест 2: Получение подписок
    print("\n[INFO] Проверка подписок...")
    subscriptions = await client.get_webhook_info()
    print(f"Подписки: {subscriptions}")
    
    await close_max_client()
    print("\n[OK] Тестирование завершено")

if __name__ == "__main__":
    asyncio.run(test_max_api())
