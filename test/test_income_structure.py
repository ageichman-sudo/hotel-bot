# test_income_structure.py
"""Проверка структуры income в транзакциях"""
import asyncio
import logging
import sys
import json

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from bot.api.litepms import get_cashbox_transactions
from datetime import date

async def test():
    print("Проверка структуры income...\n")
    
    today = date.today()
    date_russian = today.strftime("%d-%m-%Y")
    
    transactions = await get_cashbox_transactions(date_russian, date_russian)
    
    print(f"Транзакций за сегодня: {len(transactions)}\n")
    
    for idx, tx in enumerate(transactions[:3]):
        print(f"=== Транзакция #{idx+1} ===")
        print(f"  ID: {tx.get('id')}")
        print(f"  Date: {tx.get('date')}")
        print(f"  Price: {tx.get('price')}")
        print(f"  Comment: {tx.get('comment')}")
        print(f"  Type: {tx.get('type')}")
        print(f"  Income: {json.dumps(tx.get('income'), indent=4, ensure_ascii=False)}")
        print(f"  Expense: {json.dumps(tx.get('expense'), indent=4, ensure_ascii=False)}")
        print()

asyncio.run(test())
