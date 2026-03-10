# test_cash_feb15.py
"""Вывод операций по кассе за 15 февраля 2026"""
import asyncio
import logging
import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from bot.api.litepms import get_cashbox_transactions

async def test():
    print("=" * 70)
    print("КАССОВЫЕ ОПЕРАЦИИ ЗА 15 ФЕВРАЛЯ 2026")
    print("=" * 70)
    
    date_russian = "15-02-2026"
    transactions = await get_cashbox_transactions(date_russian, date_russian)
    
    print(f"\nВсего операций: {len(transactions)}\n")
    
    if not transactions:
        print("❌ Нет операций за эту дату")
        return
    
    total_income = 0.0
    total_expense = 0.0
    
    print(f"{'№':<3} {'Время':<8} {'Сумма':>12} {'Тип':<6} {'Статья':<20} {'Комментарий'}")
    print("-" * 70)
    
    for idx, tx in enumerate(transactions, 1):
        date_val = tx.get("date", "N/A")
        time_val = date_val[11:16] if len(date_val) > 11 else "N/A"
        price = float(tx.get("price", 0))
        comment = tx.get("comment", "")[:40]
        
        # Тип операции
        tx_type = tx.get("type", "")
        type_name = "Доход" if str(tx_type) == "0" or price > 0 else "Расход"
        
        # Статья дохода/расхода
        income = tx.get("income", {})
        expense = tx.get("expense", {})
        
        if isinstance(income, dict) and income.get("id", 0) > 0:
            article = income.get("title", "") or income.get("name", "")
            article_id = income.get("id", "")
        elif isinstance(expense, dict) and expense.get("id", 0) > 0:
            article = expense.get("title", "") or expense.get("name", "")
            article_id = expense.get("id", "")
        else:
            article = "(не указана)"
            article_id = "0"
        
        # Считаем итоги
        if price > 0:
            total_income += price
        else:
            total_expense += abs(price)
        
        price_fmt = f"{price:,.0f} ₽".replace(",", " ")
        print(f"{idx:<3} {time_val:<8} {price_fmt:>12} {type_name:<6} [{article_id}] {article[:20]:<20} {comment}")
    
    print("-" * 70)
    print(f"Итого ДОХОДОВ:  {total_income:,.0f} ₽".replace(",", " "))
    print(f"Итого РАСХОДОВ: {total_expense:,.0f} ₽".replace(",", " "))
    print(f"ОБОРОТ:         {total_income - total_expense:,.0f} ₽".replace(",", " "))
    print("=" * 70)

asyncio.run(test())
