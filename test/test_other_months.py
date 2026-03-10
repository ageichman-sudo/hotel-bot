import asyncio
import logging
logging.basicConfig(level=logging.INFO)

from bot.api.litepms import _request
from bot.config import LITEPMS_LOGIN, LITEPMS_API_KEY

async def test():
    params = {
        "login": LITEPMS_LOGIN,
        "hash": LITEPMS_API_KEY,
    }
    
    # Проверим операции за январь 2026
    print("Запрос кассы за январь 2026 (01-01-2026 по 31-01-2026):")
    params1 = {
        **params,
        "from_date": "01-01-2026",
        "to_date": "31-01-2026",
        "limit": 100
    }
    result1 = await _request("getCashboxTransaction", params1, use_post=True)
    print(f"Статус: {result1.get('status')}")
    print(f"Записей: {len(result1.get('data', []))}")
    if result1.get('data'):
        print("\nПоследние 5 записей января:")
        for tx in result1['data'][-5:]:
            date_val = tx.get('date', 'N/A')
            price_val = tx.get('price', 0)
            comment_val = str(tx.get('comment', ''))[:30]
            print(f"  {date_val} | {price_val:>8} ₽ | {comment_val}")
    
    # Проверим операции за март 2026
    print("\n\nЗапрос кассы за март 2026 (01-03-2026 по 31-03-2026):")
    params2 = {
        **params,
        "from_date": "01-03-2026",
        "to_date": "31-03-2026",
        "limit": 100
    }
    result2 = await _request("getCashboxTransaction", params2, use_post=True)
    print(f"Статус: {result2.get('status')}")
    print(f"Записей: {len(result2.get('data', []))}")
    if result2.get('data'):
        print("\nПервые 5 записей марта:")
        for tx in result2['data'][:5]:
            date_val = tx.get('date', 'N/A')
            price_val = tx.get('price', 0)
            comment_val = str(tx.get('comment', ''))[:30]
            print(f"  {date_val} | {price_val:>8} ₽ | {comment_val}")

asyncio.run(test())
