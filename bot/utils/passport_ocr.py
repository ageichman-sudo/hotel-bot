# bot/utils/passport_ocr.py
import logging
import re
from typing import Dict, List, Tuple, Optional
from io import BytesIO

import cv2
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)


class RussianPassportOCR:
    """
    Распознавание российского паспорта через RussianDocsOCR (PaddleOCR).
    
    GitHub: https://github.com/lievccnn/RussianDocsOCR
    
    Пример использования:
        ocr = RussianPassportOCR()
        data = await ocr.extract_from_photo(photo_bytes)
    """
    
    def __init__(self, use_gpu: bool = False):
        """
        Инициализация OCR движка.
        
        Args:
            use_gpu: Использовать ли GPU (требует paddlepaddle-gpu)
        """
        self._ocr = None
        self._use_gpu = use_gpu
        self._initialized = False
        
        # Паттерны для пост-обработки
        self.patterns = {
            "series_number": r"(\d{4})\s*(\d{6})",
            "date": r"(\d{2})\.(\d{2})\.(\d{4})",
            "code": r"(\d{3})-(\d{3})",
            "surname": r"ФАМИЛИЯ\s+([А-ЯЁ][а-яё]+)",
            "name": r"ИМЯ\s+([А-ЯЁ][а-яё]+)",
            "patronymic": r"ОТЧЕСТВО\s+([А-ЯЁ][а-яё]+)",
            "birth_date": r"ДАТА РОЖДЕНИЯ\s+(\d{2}\.\d{2}\.\d{4})",
            "sex": r"ПОЛ\s+([МЖ])",
            "issue_by": r"КЕМ ВЫДАН\s+(.+?)(?=\d{3}-\d{3}|\d{2}\.\d{2}\.\d{4}|$)",
        }
        
        logger.info("📄 RussianPassportOCR инициализирован (ленивая загрузка модели)")
    
    def _ensure_initialized(self):
        """Ленивая инициализация PaddleOCR при первом вызове."""
        if self._initialized:
            return
        
        try:
            from paddleocr import PaddleOCR
            
            logger.info("⏳ Загрузка модели RussianDocsOCR...")
            
            self._ocr = PaddleOCR(
                use_angle_cls=True,
                lang='ru',           # Русский язык
                use_gpu=self._use_gpu,
                show_log=False,
                det_model_dir=None,  # Можно указать кастомную модель RussianDocsOCR
                rec_model_dir=None,  # Можно указать кастомную модель RussianDocsOCR
            )
            
            self._initialized = True
            logger.info("✅ Модель RussianDocsOCR загружена")
            
        except ImportError as e:
            logger.error(f"❌ Не удалось импортировать PaddleOCR: {e}")
            logger.error("Установите зависимости: pip install paddlepaddle paddleocr")
            raise
        except Exception as e:
            logger.error(f"❌ Ошибка инициализации OCR: {e}", exc_info=True)
            raise
    
    async def extract_from_photo(self, photo_bytes: bytes) -> Dict[str, str]:
        """
        Извлекает данные из фотографии паспорта.
        
        Args:
            photo_bytes: Байты изображения
            
        Returns:
            Dict с полями: series, number, surname, name, patronymic,
                          birth_date, issue_date, issue_by, code, gender, error
        """
        try:
            self._ensure_initialized()
            
            # Конвертация в формат для OpenCV
            image_array = self._bytes_to_cv2(photo_bytes)
            
            # Предобработка
            image_array = self._preprocess(image_array)
            
            # Распознавание текста с координатами
            logger.debug("🔍 Начало распознавания текста...")
            result = self._ocr.ocr(image_array, cls=True)
            
            # Извлечение текстовых блоков
            text_blocks = self._extract_text_blocks(result)
            logger.debug(f"Распознано текстовых блоков: {len(text_blocks)}")
            
            # Парсинг полей
            data = self._parse_passport_fields(text_blocks)
            
            # Валидация
            if not self._validate_data(data):
                logger.warning("⚠️ Распознанные данные не прошли валидацию")
                data["validation_warning"] = "Проверьте данные вручную"
            
            logger.info(f"✅ Распознавание завершено: {data.get('surname', '?')} {data.get('name', '?')}")
            return data
            
        except Exception as e:
            logger.error(f"Ошибка распознавания паспорта: {e}", exc_info=True)
            return {"error": str(e)}
    
    def _bytes_to_cv2(self, photo_bytes: bytes) -> np.ndarray:
        """Конвертирует байты в OpenCV изображение."""
        image = Image.open(BytesIO(photo_bytes))
        image_array = np.array(image)
        
        # Конвертация RGB -> BGR для OpenCV
        if len(image_array.shape) == 3 and image_array.shape[2] == 3:
            image_array = cv2.cvtColor(image_array, cv2.COLOR_RGB2BGR)
        
        return image_array
    
    def _preprocess(self, image_array: np.ndarray) -> np.ndarray:
        """
        Предобработка изображения для улучшения OCR.
        
        - Увеличение контраста
        - Шумоподавление
        - Бинаризация
        """
        # Конвертация в оттенки серого
        if len(image_array.shape) == 3:
            gray = cv2.cvtColor(image_array, cv2.COLOR_BGR2GRAY)
        else:
            gray = image_array
        
        # Шумоподавление
        denoised = cv2.fastNlMeansDenoising(gray, h=30)
        
        # Повышение резкости
        kernel = np.array([[-1, -1, -1],
                          [-1,  8, -1],
                          [-1, -1, -1]])
        sharpened = cv2.filter2D(denoised, -1, kernel)
        
        # Адаптивная бинаризация
        binary = cv2.adaptiveThreshold(
            sharpened, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 11, 2
        )
        
        return binary
    
    def _extract_text_blocks(self, ocr_result: List) -> List[Tuple[str, List]]:
        """
        Извлекает текстовые блоки из результата OCR.
        
        Returns:
            List кортежей (текст, координаты)
        """
        text_blocks = []
        
        if not ocr_result or not ocr_result[0]:
            return text_blocks
        
        for line in ocr_result[0]:
            if line and len(line) >= 2:
                text = line[1][0]  # Текст
                coords = line[0]   # Координаты (4 угла)
                text_blocks.append((text, coords))
        
        # Сортировка по вертикали (сверху вниз)
        text_blocks.sort(key=lambda x: x[1][0][1] if x[1] else 0)
        
        return text_blocks
    
    def _parse_passport_fields(self, text_blocks: List[Tuple[str, List]]) -> Dict[str, str]:
        """
        Парсит текстовые блоки и извлекает поля паспорта.
        
        Args:
            text_blocks: Список (текст, координаты)
            
        Returns:
            Dict с распознанными полями
        """
        # Объединяем весь текст для поиска паттернов
        full_text = " ".join([tb[0] for tb in text_blocks])
        
        data = {}
        
        # Серия и номер (ищем 10 цифр)
        series_num_match = re.search(self.patterns["series_number"], full_text)
        if series_num_match:
            data["series"] = series_num_match.group(1)
            data["number"] = series_num_match.group(2)
            logger.info(f"🔢 Серия/номер: {data['series']} {data['number']}")
        
        # Дата выдачи
        date_match = re.search(self.patterns["date"], full_text)
        if date_match:
            data["issue_date"] = f"{date_match.group(1)}.{date_match.group(2)}.{date_match.group(3)}"
        
        # Код подразделения
        code_match = re.search(self.patterns["code"], full_text)
        if code_match:
            data["code"] = f"{code_match.group(1)}-{code_match.group(2)}"
        
        # Фамилия (ищем после маркера "ФАМИЛИЯ")
        surname_match = re.search(self.patterns["surname"], full_text)
        if surname_match:
            data["surname"] = surname_match.group(1)
        
        # Имя
        name_match = re.search(self.patterns["name"], full_text)
        if name_match:
            data["name"] = name_match.group(1)
        
        # Отчество
        patronymic_match = re.search(self.patterns["patronymic"], full_text)
        if patronymic_match:
            data["patronymic"] = patronymic_match.group(1)
        
        # Дата рождения
        birth_match = re.search(self.patterns["birth_date"], full_text)
        if birth_match:
            data["birth_date"] = birth_match.group(1)
        
        # Пол
        sex_match = re.search(self.patterns["sex"], full_text)
        if sex_match:
            sex = sex_match.group(1)
            data["gender"] = "1" if sex == "М" else "2"
        
        # Кем выдано (может быть многострочным)
        issue_by_match = re.search(self.patterns["issue_by"], full_text, re.DOTALL)
        if issue_by_match:
            data["issue_by"] = issue_by_match.group(1).strip()
        
        # Альтернативный парсинг: поиск по координатам/позиции
        data = self._parse_by_position(text_blocks, data)
        
        return data
    
    def _parse_by_position(self, text_blocks: List[Tuple[str, List]], 
                          existing_data: Dict[str, str]) -> Dict[str, str]:
        """
        Парсинг на основе позиции текста на изображении.
        
        Для российского паспорта:
        - Серия/номер: верхняя часть, по центру
        - Фамилия/Имя: левая колонка, после "ФАМИЛИЯ"/"ИМЯ"
        - Дата рождения: после "ДАТА РОЖДЕНИЯ"
        """
        # Если уже распознано — не переопределяем
        if existing_data.get("surname") and existing_data.get("name"):
            return existing_data
        
        # Поиск ФИО по позиции (после ключевых слов)
        for i, (text, coords) in enumerate(text_blocks):
            text_upper = text.upper()
            
            if "ФАМИЛИЯ" in text_upper and i + 1 < len(text_blocks):
                existing_data["surname"] = text_blocks[i + 1][0].strip()
            
            if "ИМЯ" in text_upper and i + 1 < len(text_blocks):
                existing_data["name"] = text_blocks[i + 1][0].strip()
            
            if "ОТЧЕСТВО" in text_upper and i + 1 < len(text_blocks):
                existing_data["patronymic"] = text_blocks[i + 1][0].strip()
        
        return existing_data
    
    def _validate_data(self, data: Dict[str, str]) -> bool:
        """
        Валидация распознанных данных.
        
        Проверяет:
        - Наличие серии и номера
        - Формат серийного номера
        """
        required_fields = ["series", "number"]
        
        for field in required_fields:
            if field not in data:
                logger.warning(f"⚠️ Отсутствует поле: {field}")
                return False
        
        # Проверка формата серии (4 цифры)
        series = data.get("series", "")
        if not re.match(r"^\d{4}$", series):
            logger.warning(f"⚠️ Неверный формат серии: {series}")
            return False
        
        # Проверка формата номера (6 цифр)
        number = data.get("number", "")
        if not re.match(r"^\d{6}$", number):
            logger.warning(f"⚠️ Неверный формат номера: {number}")
            return False
        
        return True
