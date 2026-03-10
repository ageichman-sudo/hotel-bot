# test_api_raw.py
"""Прямой вызов getCashboxTransaction with from_date=2026-02-15"""
import asyncio
import json
import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from bot.api.litepms import _request
from bot.config import LITEPMS_LOGIN, LITEPMS_API_KEY

async def test():
    print("=" * 80)
    print("ПРЯМОЙ ВЫЗОВ getCashboxTransaction")
    print("=" * 80)
    print(f"Login: {LITEPMS_LOGIN}")
    print(f"API Key: {LITEPMS_API_KEY}")
    print("=" * 80)
    
    params = {
        "login": LITEPMS_LOGIN,
        "hash": LITEPMS_API_KEY,
        "from_date": "2026-02-15",
        "to_date": "2026-02-15",
    }
    
    print(f"\nПараметры запроса:")
    print(f"  from_date: 2026-02-15")
    print(f"  to_date:   2026-02-15")
    print()
    
    result = await _request("getCashboxTransaction", params, use_post=True)
    
    print(f"Статус: {result.get('status')}")
    print(f"Кол-во записей: {len(result.get('data', []))}")
    print()
    
    if result.get('data'):
        print("ПОЛНЫЙ JSON ОТВЕТ:")
        print("-" * 80)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print("Нет данных")

asyncio.run(test())
