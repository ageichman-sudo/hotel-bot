import asyncio
import logging
logging.basicConfig(level=logging.DEBUG)

from bot.api.litepms import get_cashbox_transactions
from datetime import date, timedelta

async def test():
    # Проверяем разные даты
    dates = [
        ("Сегодня", date.today()),
        ("Вчера", date.today() - timedelta(days=1)),
        ("15 февраля", date(2026, 2, 15)),
        ("10 февраля", date(2026, 2, 10)),
        ("1 февраля", date(2026, 2, 1)),
    ]
    
    for label, d in dates:
        print(f"\n{label} ({d}):")
        tx = await get_cashbox_transactions(d.isoformat(), d.isoformat())
        print(f"  Транзакций: {len(tx)}")
        if tx:
            print(f"  Первая: {tx[0].get('date', 'N/A')} - {tx[0].get('price', 0)} ₽")

asyncio.run(test())
