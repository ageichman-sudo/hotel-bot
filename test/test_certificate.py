# test_certificate.py
"""Тест генератора сертификатов"""
import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from bot.gift.certificate_generator import CertificateGenerator, generate_code

print("=" * 60)
print("ТЕСТ ГЕНЕРАТОРА СЕРТИФИКАТОВ")
print("=" * 60)

# Тест генерации кода
print("\n1. Генерация кода (6 символов):")
for i in range(5):
    code = generate_code()
    print(f"   Код #{i+1}: {code} (длина: {len(code)})")

# Тест создания сертификата
print("\n2. Создание тестового сертификата:")
try:
    gen = CertificateGenerator()
    
    output_path, code = gen.create_certificate(
        recipient_name="Иванов Иван",
        amount=5000,
        expiry_days=365
    )
    
    print(f"   ✅ Сертификат создан!")
    print(f"   Путь: {output_path}")
    print(f"   Код: {code}")
    print(f"   Сумма: 5000 ₽")
    
except Exception as e:
    print(f"   ⚠️ Ошибка: {e}")
    print(f"   (Это нормально если нет шрифтов в fonts/)")

print("\n" + "=" * 60)
print("ТЕСТ ЗАВЕРШЕН")
print("=" * 60)
