# certificates/show_grid.py
"""
Скрипт для создания шаблона с координатной сеткой.
Помогает определить координаты для полей сертификата.
"""
import sys
from PIL import Image, ImageDraw, ImageFont

# Включаем UTF-8 для Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")


def show_template_grid(
    template_path="certificates/template.png",
    output_path="certificates/template_with_grid.png",
    grid_size=100,
    width=1183,
    height=1537
):
    """
    Создает копию шаблона с сеткой и координатами.
    
    Args:
        template_path: Путь к шаблону
        output_path: Куда сохранить результат
        grid_size: Размер ячейки сетки в пикселях
    """
    try:
        img = Image.open(template_path)
        width, height = img.size
    except FileNotFoundError:
        # Создаем тестовый шаблон если нет файла
        print(f"⚠️ Шаблон {template_path} не найден. Создаю тестовый...")
        img = Image.new('RGB', (width, height), color='#FFF8F0')
        draw = ImageDraw.Draw(img)
        draw.rectangle([50, 50, width-50, height-50], outline='#C9A55C', width=5)
        draw.text((width//2, height//2), "ШАБЛОН СЕРТИФИКАТА\n1183x1537px", fill='#CCCCCC', anchor='mm', font=ImageFont.load_default())
    
    draw = ImageDraw.Draw(img)
    width, height = img.size
    
    # Рисуем сетку
    for x in range(0, width, grid_size):
        draw.line([(x, 0), (x, height)], fill="#FF000080", width=1)
    
    for y in range(0, height, grid_size):
        draw.line([(0, y), (width, y)], fill="#FF000080", width=1)
    
    # Подписываем координаты
    try:
        font = ImageFont.truetype("fonts/Montserrat-Regular.ttf", 20)
    except:
        font = ImageFont.load_default()
    
    for x in range(0, width, grid_size):
        draw.text((x + 5, 5), str(x), font=font, fill="#FF0000")
    
    for y in range(0, height, grid_size):
        draw.text((5, y + 5), str(y), font=font, fill="#FF0000")
    
    # Центр
    center_x, center_y = width // 2, height // 2
    draw.line([(center_x - 20, center_y), (center_x + 20, center_y)], fill="#00FF00", width=2)
    draw.line([(center_x, center_y - 20), (center_x, center_y + 20)], fill="#00FF00", width=2)
    draw.text(
        (center_x + 25, center_y),
        f"Центр: {center_x},{center_y}",
        font=font,
        fill="#00FF00"
    )
    
    # Сохраняем
    img.save(output_path)
    print(f"✅ Шаблон с сеткой сохранен: {output_path}")
    print(f"📐 Размер шаблона: {width}x{height}px")
    print(f"\n📝 Пример конфигурации полей:")
    print(f"""
    "fields": {{
        "recipient_name": {{
            "x": {center_x},
            "y": {center_y - 100},
            "font": "fonts/Montserrat-Bold.ttf",
            "font_size": 48,
            "color": "#000000",
            "anchor": "mm"
        }},
        "amount": {{
            "x": {center_x},
            "y": {center_y},
            "font": "fonts/Montserrat-Bold.ttf",
            "font_size": 64,
            "color": "#C9A55C",
            "anchor": "mm"
        }},
        "activation_code": {{
            "x": {center_x},
            "y": {center_y + 100},
            "font": "fonts/Montserrat-Mono.ttf",
            "font_size": 36,
            "color": "#333333",
            "anchor": "mm",
            "prefix": "Код: "
        }}
    }}
    """)
    
    return width, height


if __name__ == "__main__":
    show_template_grid()
