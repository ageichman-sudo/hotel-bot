import asyncio
import logging
logging.basicConfig(level=logging.DEBUG)

from bot.api.litepms import get_cashbox_transactions
from datetime import date

async def test():
    # Тестируем разные форматы даты
    d = date(2026, 2, 15)
    
    # Формат 1: YYYY-MM-DD (ISO)
    print(f"\n1. ISO формат (YYYY-MM-DD): {d.isoformat()}")
    tx1 = await get_cashbox_transactions(d.isoformat(), d.isoformat())
    print(f"   Транзакций: {len(tx1)}")
    
    # Формат 2: DD-MM-YYYY (как в документации API)
    d_russian = d.strftime("%d-%m-%Y")
    print(f"\n2. Русский формат (DD-MM-YYYY): {d_russian}")
    tx2 = await get_cashbox_transactions(d_russian, d_russian)
    print(f"   Транзакций: {len(tx2)}")
    if tx2:
        print(f"   Первая транзакция: {tx2[0]}")

asyncio.run(test())
