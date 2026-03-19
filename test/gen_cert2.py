import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from bot.gift.certificate_generator import CertificateGenerator

gen = CertificateGenerator()
path, code = gen.create_certificate(recipient_name='Анна', amount=10000)
print(f'✅ Сертификат: {code}')
print(f'💰 Сумма: 10000 ₽')
print(f'📁 Файл: {path}')
