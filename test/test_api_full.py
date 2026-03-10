import asyncio
import logging
logging.basicConfig(level=logging.INFO)

from bot.api.litepms import _request, get_cashbox_transactions
from bot.config import LITEPMS_LOGIN, LITEPMS_API_KEY

async def test():
    print("Тестирование подключения к LitePMS API\n")
    print(f"Login: {LITEPMS_LOGIN}")
    print(f"API Key: {LITEPMS_API_KEY[:10]}...")
    
    # Тест 1: Получение информации об отеле
    print("\n1. Получение информации об отеле (getHotelInfo):")
    result = await _request("getHotelInfo", {})
    print(f"   Статус: {result.get('status')}")
    if result.get('data'):
        print(f"   Отель: {result['data'].get('title', 'N/A')}")
    
    # Тест 2: Получение номеров
    print("\n2. Получение номеров (getRooms):")
    result2 = await _request("getRooms", {})
    print(f"   Статус: {result2.get('status')}")
    print(f"   Номеров: {len(result2.get('data', []))}")
    
    # Тест 3: Кассовые операции за СЕГОДНЯ
    from datetime import date
    today = date.today()
    d_russian = today.strftime("%d-%m-%Y")
    print(f"\n3. Касса за сегодня ({d_russian}):")
    tx = await get_cashbox_transactions(d_russian, d_russian)
    print(f"   Транзакций: {len(tx)}")
    
    # Тест 4: Кассовые операции за 15 февраля с явным указанием типа
    print(f"\n4. Касса за 15-02-2026 (с type=0 доход):")
    params = {
        "from_date": "15-02-2026",
        "to_date": "15-02-2026",
        "type": 0  # только доход
    }
    result4 = await _request("getCashboxTransaction", params, use_post=True)
    print(f"   Статус: {result4.get('status')}")
    print(f"   Транзакций: {len(result4.get('data', []))}")
    if result4.get('data'):
        for tx in result4['data'][:3]:
            print(f"   - {tx.get('date')}: {tx.get('price')} ₽ ({tx.get('comment', '')})")

asyncio.run(test())
