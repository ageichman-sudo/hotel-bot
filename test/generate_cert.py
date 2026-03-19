# generate_cert.py
"""Генерация тестового сертификата"""
import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from bot.gift.certificate_generator import CertificateGenerator

print("=" * 60)
print("ГЕНЕРАЦИЯ ПОДАРОЧНОГО СЕРТИФИКАТА")
print("=" * 60)

try:
    gen = CertificateGenerator()
    
    # Генерируем сертификат
    print("\n🎁 Генерация...")
    output_path, code = gen.create_certificate(
        recipient_name="Сергей",
        amount=5000,
        expiry_days=365,
        issuer_name="Глэмпинг Холмы"
    )
    
    print(f"\n✅ Сертификат создан!")
    print(f"📁 Файл: {output_path}")
    print(f"🔑 Код: {code}")
    print(f"💰 Сумма: 5000 ₽")
    print(f"👤 Получатель: Сергей")
    print(f"📅 Срок: 365 дней")
    
    # Показываем путь к файлу
    import os
    abs_path = os.path.abspath(output_path)
    print(f"\n📂 Полный путь: {abs_path}")
    print("\nОткройте файл в любом просмотрщике изображений!")
    
except Exception as e:
    print(f"\n❌ Ошибка: {e}")
    print("\nВозможные причины:")
    print("  1. Нет шрифтов в fonts/")
    print("  2. Нет шаблона certificates/template.png")
    print("  3. Ошибка в certificates/template_config.json")

print("\n" + "=" * 60)
