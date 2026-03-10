# -*- coding: utf-8 -*-
"""Тест обработки команды /arrival из MAX мессенджера"""
import asyncio
import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from bot.api.max import get_max_client, close_max_client
from bot.handlers.max_messages import get_max_handler, MaxMessage

async def test_max_arrival():
    print("[TEST] Тестирование /arrival в MAX мессенджере")
    print("=" * 50)
    
    client = get_max_client()
    handler = get_max_handler()
    
    if not client:
        print("[ERROR] MAX клиент не инициализирован!")
        return
    
    # Получение информации о боте
    print("\n[1] Информация о боте...")
    bot_info = await client.get_bot_info()
    print(f"    Бот: {bot_info.get('name', 'N/A')}")
    print(f"    Username: {bot_info.get('username', 'N/A')}")
    
    # Получение чатов (для тестирования нужен chat_id)
    print("\n[2] Получение списка чатов...")
    chats = await client._request("GET", "/chats")
    print(f"    Чаты: {chats}")
    
    if not chats.get("chats"):
        print("\n[WARNING] Нет доступных чатов!")
        print("    Для тестирования:")
        print("    1. Откройте MAX мессенджер")
        print("    2. Найдите бота: @id732711315296_bot")
        print("    3. Отправьте команду /start")
        print("    4. Запустите этот тест снова")
        await close_max_client()
        return
    
    # Берем первый чат для теста
    chat_id = chats["chats"][0].get("id")
    print(f"\n[3] Тестирование на чате: {chat_id}")
    
    # Эмуляция команды /arrival
    print("\n[4] Отправка команды /arrival...")
    
    # Создаем тестовое сообщение
    test_message = MaxMessage(
        message_id="test_001",
        chat_id=str(chat_id),
        from_user_id="test_user",
        from_user_name="Test User",
        text="/arrival"
    )
    
    # Обрабатываем сообщение
    print("    Обработка сообщения...")
    await handler.handle_message(test_message)
    print("    [OK] Команда отправлена!")
    
    print("\n" + "=" * 50)
    print("[OK] Тестирование завершено")
    print("\nПроверьте MAX мессенджер для получения ответа!")
    
    await close_max_client()

if __name__ == "__main__":
    asyncio.run(test_max_arrival())
