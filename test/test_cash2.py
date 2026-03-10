#!/usr/bin/env python3
"""
Тестирование функции /cash2
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from bot.api.litepms import get_terms_categories, get_terms_by_category, get_income_categories, get_expense_categories, get_payment_types

async def test_cash2_functionality():
    print("[TEST] Testing /cash2 functionality...")
    
    # Проверим, можем ли мы получить справочники из LitePMS
    print("\n1. Checking getting dictionaries from LitePMS...")
    
    try:
        # Получаем категории справочников
        print("   Requesting dictionary categories...")
        categories = await get_terms_categories()
        print(f"   [OK] Got {len(categories)} dictionary categories")
        for cat in categories:
            print(f"      - {cat.get('id')}: {cat.get('title')}")
    except Exception as e:
        print(f"   [ERROR] Error getting dictionary categories: {e}")
        return
    
    # Проверим получение способов оплаты
    print("\n2. Checking getting payment methods...")
    try:
        payment_types = await get_payment_types()
        print(f"   [OK] Got {len(payment_types)} payment methods")
        for pt in payment_types:
            print(f"      - {pt.get('id')}: {pt.get('title')}")
    except Exception as e:
        print(f"   [ERROR] Error getting payment methods: {e}")
    
    # Проверим получение статей доходов
    print("\n3. Checking getting income categories...")
    try:
        income_cats = await get_income_categories()
        print(f"   [OK] Got {len(income_cats)} income categories")
        for ic in income_cats:
            print(f"      - {ic.get('id')}: {ic.get('title')}")
    except Exception as e:
        print(f"   [ERROR] Error getting income categories: {e}")
    
    # Проверим получение статей расходов
    print("\n4. Checking getting expense categories...")
    try:
        expense_cats = await get_expense_categories()
        print(f"   [OK] Got {len(expense_cats)} expense categories")
        for ec in expense_cats:
            print(f"      - {ec.get('id')}: {ec.get('title')}")
    except Exception as e:
        print(f"   [ERROR] Error getting expense categories: {e}")
    
    print("\n[OK] Testing /cash2 functionality completed")

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_cash2_functionality())