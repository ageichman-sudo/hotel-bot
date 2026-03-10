import asyncio
import logging
import json
logging.basicConfig(level=logging.INFO)

from bot.api.litepms import _request
from bot.config import LITEPMS_LOGIN, LITEPMS_API_KEY

async def test():
    params = {
        "login": LITEPMS_LOGIN,
        "hash": LITEPMS_API_KEY,
    }
    
    # Тест: Запрос с limit=1000 (может по умолчанию 100 и операция не попадает)
    print("Запрос кассы за 15-02-2026 с limit=1000:")
    params1 = {
        **params, 
        "from_date": "15-02-2026", 
        "to_date": "15-02-2026",
        "limit": 1000
    }
    result1 = await _request("getCashboxTransaction", params1, use_post=True)
    print(f"Статус: {result1.get('status')}")
    print(f"Данные: {json.dumps(result1, indent=2, ensure_ascii=False)[:500]}")
    
    # Проверка полей ответа
    print("\n\nПоля ответа:")
    for key in result1.keys():
        print(f"  {key}: {type(result1[key])}")
    
    # Тест: Получение операций за период с 1 по 28 февраля
    print("\n\nЗапрос за период 01-02-2026 по 28-02-2026:")
    params2 = {
        **params,
        "from_date": "01-02-2026",
        "to_date": "28-02-2026",
        "limit": 1000
    }
    result2 = await _request("getCashboxTransaction", params2, use_post=True)
    print(f"Статус: {result2.get('status')}")
    print(f"Всего записей: {len(result2.get('data', []))}")
    
    if result2.get('data'):
        print("\nПервые 5 записей:")
        for tx in result2['data'][:5]:
            date_val = tx.get('date', 'N/A')
            price_val = tx.get('price', 0)
            comment_val = tx.get('comment', '')[:30]
            income = tx.get('income', {})
            income_name = income.get('name', '') if isinstance(income, dict) else ''
            print(f"  {date_val} | {price_val:>8} ₽ | {income_name} | {comment_val}")

asyncio.run(test())
