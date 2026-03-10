# test_dates_api.py
"""Проверка API за разные даты"""
import asyncio
import logging
import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from bot.api.litepms import get_cashbox_transactions
from datetime import date, timedelta

async def test():
    print("ПРОВЕРКА API ЗА РАЗНЫЕ ДАТЫ\n")
    
    # Проверяем 5 разных дат
    for i in range(4, -1, -1):
        d = date.today() - timedelta(days=i)
        date_russian = d.strftime("%d-%m-%Y")
        date_iso = d.isoformat()
        
        print(f"Дата: {d.strftime('%d.%m.%Y')}")
        print(f"  Формат DD-MM-YYYY: {date_russian}")
        print(f"  Формат ISO: {date_iso}")
        
        # Запрос с DD-MM-YYYY
        tx1 = await get_cashbox_transactions(date_russian, date_russian)
        print(f"  Транзакций (DD-MM-YYYY): {len(tx1)}")
        if tx1:
            for t in tx1[:2]:
                print(f"    - {t.get('date')}: {t.get('price')} ₽")
        
        print()

asyncio.run(test())
