# bot/gift/certificate_generator.py
"""
Генератор подарочных сертификатов
Использует Pillow для наложения текста на шаблон
"""
import secrets
import string
import json
from datetime import date, timedelta
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def generate_code() -> str:
    """
    Генерирует уникальный код активации (6 символов: латиница + цифры).
    
    Примеры: A7B9C2, X5Y3Z8, M4N6P1
    """
    chars = string.ascii_uppercase + string.digits  # A-Z + 0-9
    code = ''.join(secrets.choice(chars) for _ in range(6))
    return code


class CertificateGenerator:
    """Генератор сертификатов на основе шаблона."""
    
    def __init__(self, config_path="certificates/template_config.json"):
        """
        Инициализация генератора.
        
        Args:
            config_path: Путь к JSON конфигу с координатами полей
        """
        self.config_path = Path(config_path)
        self.config = self._load_config()
        
        # Кэш шрифтов
        self._fonts = {}
    
    def _load_config(self) -> dict:
        """Загружает конфигурацию из JSON."""
        if not self.config_path.exists():
            # Конфигурация по умолчанию
            return {
                "template": "certificates/template.png",
                "width": 1080,
                "height": 720,
                "fields": {
                    "recipient_name": {
                        "x": 540,
                        "y": 280,
                        "font": "fonts/Montserrat-Bold.ttf",
                        "font_size": 48,
                        "color": "#000000",
                        "anchor": "mm",
                        "max_length": 50
                    },
                    "amount": {
                        "x": 540,
                        "y": 380,
                        "font": "fonts/Montserrat-Bold.ttf",
                        "font_size": 64,
                        "color": "#C9A55C",
                        "anchor": "mm",
                        "suffix": " ₽"
                    },
                    "expiry_date": {
                        "x": 540,
                        "y": 480,
                        "font": "fonts/Montserrat-Regular.ttf",
                        "font_size": 32,
                        "color": "#666666",
                        "anchor": "mm",
                        "format": "%d.%m.%Y"
                    },
                    "activation_code": {
                        "x": 540,
                        "y": 580,
                        "font": "fonts/Montserrat-Mono.ttf",
                        "font_size": 36,
                        "color": "#333333",
                        "anchor": "mm",
                        "prefix": "Код: "
                    }
                }
            }
        
        with open(self.config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _get_font(self, font_path: str, font_size: int) -> ImageFont.FreeTypeFont:
        """Получает или загружает шрифт."""
        cache_key = f"{font_path}:{font_size}"
        
        if cache_key not in self._fonts:
            try:
                self._fonts[cache_key] = ImageFont.truetype(font_path, font_size)
            except IOError:
                # Если шрифт не найден, используем стандартный
                self._fonts[cache_key] = ImageFont.load_default()
        
        return self._fonts[cache_key]
    
    def create_certificate(
        self,
        recipient_name: str,
        amount: int,
        expiry_days: int = 365,
        issuer_name: str = None,
        appeal: str = None
    ) -> tuple[str, str]:
        """
        Создает сертификат.

        Args:
            recipient_name: Имя получателя
            amount: Номинал в рублях
            expiry_days: Срок действия в днях (по умолчанию 365)
            issuer_name: Кто выдал (опционально)
            appeal: Текст обращения (по умолчанию "Ты стал обладателем")

        Returns:
            tuple: (путь_к_файлу, код_активации)
        """
        # Генерируем код и дату
        code = generate_code()
        expiry_date = date.today() + timedelta(days=expiry_days)

        # Открываем шаблон
        template_path = self.config.get('template', 'certificates/template.png')
        img = Image.open(template_path)
        draw = ImageDraw.Draw(img)

        # Данные для заполнения
        data = {
            'recipient_name': recipient_name,
            'amount': amount,
            'expiry_date': expiry_date,
            'activation_code': code,
            'issuer_name': issuer_name or 'Глэмпинг Холмы',
            'appeal': appeal or 'Ты стал обладателем'
        }
        
        # Заполняем поля в правильном порядке
        for field_name, config in self.config['fields'].items():
            value = self._get_field_value(field_name, data, config)
            self._draw_field(draw, config, value)
        
        # Сохраняем
        output_dir = Path('certificates/generated')
        output_dir.mkdir(exist_ok=True)
        output_path = output_dir / f"{code}.png"
        img.save(output_path, "PNG")
        
        return str(output_path), code
    
    def _get_field_value(self, field_name: str, data: dict, config: dict) -> str:
        """Получает и форматирует значение поля."""

        # Для поля greeting используем шаблон
        if field_name == 'greeting':
            name = data.get('recipient_name', 'Гость')
            # Склоняем имя или оставляем как есть
            template = config.get('template', '{name}!')
            value = template.replace('{name}', name)
        # Для поля appeal используем текст из данных или конфига
        elif field_name == 'appeal':
            value = data.get('appeal', config.get('text', 'Ты стал обладателем'))
        # Для остальных полей стандартная логика
        else:
            value = data.get(field_name, '')

        # Применяем префикс
        if 'prefix' in config:
            value = config['prefix'] + str(value)

        # Применяем суффикс
        if 'suffix' in config:
            value = str(value) + config['suffix']

        # Форматируем дату
        if 'format' in config and hasattr(value, 'strftime'):
            value = value.strftime(config['format'])

        # Ограничиваем длину
        if 'max_length' in config and len(str(value)) > config['max_length']:
            value = str(value)[:config['max_length'] - 3] + '...'

        return value
    
    def _draw_field(self, draw: ImageDraw.ImageDraw, config: dict, value: str):
        """Рисует текст на изображении."""
        font = self._get_font(config['font'], config['font_size'])
        
        draw.text(
            (config['x'], config['y']),
            value,
            font=font,
            fill=config['color'],
            anchor=config.get('anchor', 'lm')
        )
    
    def check_code_unique(self, code: str, db_connection=None) -> bool:
        """
        Проверяет уникальность кода.
        
        Args:
            code: Код для проверки
            db_connection: Подключение к БД (опционально)
        
        Returns:
            bool: True если код уникален
        """
        if db_connection is None:
            # Простая проверка без БД (для тестов)
            return True
        
        cursor = db_connection.cursor()
        cursor.execute("SELECT 1 FROM gift_certificates WHERE code = ?", (code,))
        return cursor.fetchone() is None
    
    def generate_unique_code(self, db_connection=None, max_attempts: int = 10) -> str:
        """
        Генерирует уникальный код активации.
        
        Args:
            db_connection: Подключение к БД
            max_attempts: Максимум попыток генерации
        
        Returns:
            str: Уникальный код
        """
        for _ in range(max_attempts):
            code = generate_code()
            if self.check_code_unique(code, db_connection):
                return code
        
        # Если не удалось сгенерировать уникальный код
        raise RuntimeError("Не удалось сгенерировать уникальный код активации")
