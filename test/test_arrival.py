# -*- coding: utf-8 -*-
"""Тест команды /arrival"""
import asyncio
import sys
from datetime import date, timedelta

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from bot.api.litepms import search_checkins, format_guest_name, is_active_status, fetch_rooms_by_categories
from bot.config import ARRIVAL_CATEGORIES

async def test_arrival():
    print("[TEST] Тестирование команды /arrival")
    print("=" * 50)
    
    # Шаг 1: Проверка категорий
    print(f"\n[1] Категории для заездов: {ARRIVAL_CATEGORIES}")
    
    if not ARRIVAL_CATEGORIES:
        print("[ERROR] Категории не настроены!")
        return
    
    # Шаг 2: Получение номеров по категориям
    print(f"\n[2] Получение номеров для категорий...")
    target_rooms = await fetch_rooms_by_categories(ARRIVAL_CATEGORIES)
    print(f"    Найдено номеров: {len(target_rooms)}")
    for room_id, room_name in list(target_rooms.items())[:5]:
        print(f"    - {room_name} (ID: {room_id})")
    
    if not target_rooms:
        print("[ERROR] Номера не найдены!")
        return
    
    # Шаг 3: Поиск заездов
    today = date.today()
    tomorrow = today + timedelta(days=1)
    
    print(f"\n[3] Поиск заездов с {today} по {tomorrow}...")
    bookings = await search_checkins(today.isoformat(), tomorrow.isoformat())
    print(f"    Найдено бронирований: {len(bookings)}")
    
    # Шаг 4: Фильтрация активных заездов
    active_bookings = [
        b for b in bookings 
        if is_active_status(b.get("status_id")) and str(b["room_id"]) in target_rooms
    ]
    
    print(f"\n[4] Активные заезды в целевых номерах: {len(active_bookings)}")
    
    # Шаг 5: Вывод результатов
    if active_bookings:
        print("\n" + "=" * 50)
        print("[RESULT] Список заездов:")
        print("=" * 50)
        
        for b in active_bookings:
            guest = format_guest_name(b)
            room_name = target_rooms.get(str(b['room_id']), f"ID {b['room_id']}")
            total_guests = int(b.get('person', 1)) + int(b.get('person_add', 0))
            date_in = b['date_in'][:10]
            
            print(f"  📅 {date_in} | {room_name} | {guest} ({total_guests} гостя)")
    else:
        print("\n[INFO] Нет активных заездов на сегодня/завтра")
    
    print("\n" + "=" * 50)
    print("[OK] Тестирование завершено")

if __name__ == "__main__":
    asyncio.run(test_arrival())
