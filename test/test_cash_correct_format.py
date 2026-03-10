# test_cash_correct_format.py
"""Тест с правильным форматом даты YYYY-MM-DD"""
import asyncio
import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from bot.api.litepms import _request
from bot.config import LITEPMS_LOGIN, LITEPMS_API_KEY

async def test():
    print("=" * 70)
    print("ТЕСТ С ПРАВИЛЬНЫМ ФОРМАТОМ YYYY-MM-DD")
    print("=" * 70)
    
    params = {
        "login": LITEPMS_LOGIN,
        "hash": LITEPMS_API_KEY,
    }
    
    # Тест 1: Запрос за 15 февраля с форматом YYYY-MM-DD
    print("\n15 февраля 2026 (YYYY-MM-DD):")
    params1 = {
        **params,
        "from_date": "2026-02-15",
        "to_date": "2026-02-15",
    }
    result1 = await _request("getCashboxTransaction", params1, use_post=True)
    print(f"   Статус: {result1.get('status')}")
    print(f"   Транзакций: {len(result1.get('data', []))}")
    if result1.get('data'):
        for tx in result1['data'][:5]:
            print(f"   - {tx.get('date')}: {tx.get('price')} ₽ ({tx.get('comment', '')[:30]})")
    
    # Тест 2: Запрос за период с 1 по 20 февраля
    print("\nПериод 01-20 февраля 2026:")
    params2 = {
        **params,
        "from_date": "2026-02-01",
        "to_date": "2026-02-20",
    }
    result2 = await _request("getCashboxTransaction", params2, use_post=True)
    print(f"   Статус: {result2.get('status')}")
    print(f"   Транзакций: {len(result2.get('data', []))}")
    if result2.get('data'):
        print(f"\n   Первые 10 транзакций:")
        for tx in result2['data'][:10]:
            print(f"   - {tx.get('date')}: {tx.get('price')} ₽ ({tx.get('comment', '')[:30]})")
    
    # Тест 3: Запрос за сегодня
    from datetime import date
    today = date.today().isoformat()
    print(f"\nСегодня ({today}):")
    params3 = {
        **params,
        "from_date": today,
        "to_date": today,
    }
    result3 = await _request("getCashboxTransaction", params3, use_post=True)
    print(f"   Статус: {result3.get('status')}")
    print(f"   Транзакций: {len(result3.get('data', []))}")
    if result3.get('data'):
        for tx in result3['data'][:5]:
            print(f"   - {tx.get('date')}: {tx.get('price')} ₽ ({tx.get('comment', '')[:30]})")

asyncio.run(test())
