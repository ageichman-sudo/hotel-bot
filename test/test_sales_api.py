# test_sales_api.py
"""Тестирование API для /sales3"""
import asyncio
import logging
import sys
from datetime import date, timedelta

# Включаем UTF-8 для Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

logging.basicConfig(level=logging.DEBUG)

from bot.api.litepms import get_cashbox_transactions
from bot.config import DOPY_INCOME_ID, LITEPMS_LOGIN, LITEPMS_API_KEY

async def test():
    print("=" * 60)
    print("ТЕСТИРОВАНИЕ API ДЛЯ /sales3")
    print("=" * 60)
    print(f"LitePMS Login: {LITEPMS_LOGIN}")
    print(f"LitePMS API Key: {LITEPMS_API_KEY[:10]}...")
    print(f"Статья доходов (DOPY): {DOPY_INCOME_ID}")
    print("=" * 60)
    
    TARGET_INCOME_ID = str(DOPY_INCOME_ID)
    today = date.today()
    
    # Тест за последние 3 дня (для быстроты)
    for i in range(2, -1, -1):
        d = today - timedelta(days=i)
        date_russian = d.strftime("%d-%m-%Y")
        
        print(f"\n📅 {d.strftime('%d.%m.%Y')} ({date_russian}):")
        
        # Прямой запрос к API
        transactions = await get_cashbox_transactions(date_russian, date_russian)
        
        print(f"   Всего транзакций: {len(transactions)}")
        
        if transactions:
            print(f"   Первые 5 транзакций:")
            for idx, tx in enumerate(transactions[:5]):
                price = tx.get('price', 0)
                comment = tx.get('comment', '')[:40]
                income = tx.get('income', {})
                if isinstance(income, dict):
                    income_id = str(income.get('id', ''))
                    income_name = income.get('name', '')
                else:
                    income_id = 'N/A'
                    income_name = 'N/A'
                
                match = "✅" if income_id == TARGET_INCOME_ID else "  "
                print(f"   {match} [{idx+1}] {price:>8} ₽ | {income_id} | {income_name[:20]} | {comment}")
        
        # Считаем сумму по статье 9534
        total = 0.0
        for tx in transactions:
            try:
                price = float(tx.get("price", 0))
                income = tx.get("income", {})
                if isinstance(income, dict):
                    income_id = str(income.get("id", ""))
                    if price > 0 and income_id == TARGET_INCOME_ID:
                        total += price
            except:
                pass
        
        print(f"   💰 Итого по статье {TARGET_INCOME_ID}: {total:,.0f} ₽")
    
    print("\n" + "=" * 60)
    print("ТЕСТ ЗАВЕРШЕН")
    print("=" * 60)

asyncio.run(test())
