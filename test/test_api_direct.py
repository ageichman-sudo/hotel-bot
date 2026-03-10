import asyncio
import logging
logging.basicConfig(level=logging.INFO)

from bot.api.litepms import _request
from bot.config import LITEPMS_LOGIN, LITEPMS_API_KEY

async def test():
    # Прямой запрос к API с разными параметрами
    params = {
        "login": LITEPMS_LOGIN,
        "hash": LITEPMS_API_KEY,
    }
    
    # Тест 1: Запрос за 15 февраля
    print("\n1. Запрос за 15-02-2026:")
    params1 = {**params, "from_date": "15-02-2026", "to_date": "15-02-2026"}
    result1 = await _request("getCashboxTransaction", params1, use_post=True)
    print(f"   Статус: {result1.get('status')}")
    print(f"   Данные: {len(result1.get('data', []))} записей")
    if result1.get('data'):
        print(f"   Первая запись: {result1['data'][0]}")
    
    # Тест 2: Запрос за период с 1 по 20 февраля
    print("\n2. Запрос за период 01-02-2026 по 20-02-2026:")
    params2 = {**params, "from_date": "01-02-2026", "to_date": "20-02-2026"}
    result2 = await _request("getCashboxTransaction", params2, use_post=True)
    print(f"   Статус: {result2.get('status')}")
    print(f"   Данные: {len(result2.get('data', []))} записей")
    if result2.get('data'):
        print(f"   Первая запись: {result2['data'][0].get('date')} - {result2['data'][0].get('price')} ₽")
        print(f"   Последняя запись: {result2['data'][-1].get('date')}")
    
    # Тест 3: Запрос без дат (текущий день)
    print("\n3. Запрос без дат (текущий день):")
    params3 = {**params}
    result3 = await _request("getCashboxTransaction", params3, use_post=True)
    print(f"   Статус: {result3.get('status')}")
    print(f"   Данные: {len(result3.get('data', []))} записей")

asyncio.run(test())
