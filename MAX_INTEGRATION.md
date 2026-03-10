# Интеграция с MAX Messenger

## 📋 Обзор

Бот поддерживает работу с мессенджером **MAX** (platform-api.max.ru) параллельно с Telegram.

## 🔐 Получение токена

1. Создайте бота в MAX Messenger через [@BotFather](https://t.me/BotFather) аналог в MAX
2. Получите API токен в настройках бота
3. Добавьте токен в `.env`

## ⚙️ Настройка

### Переменные окружения

```env
# MAX Messenger API
MAX_API_TOKEN=your_max_api_token_here
MAX_API_URL=https://platform-api.max.ru
MAX_USE_POLLING=true
MAX_WEBHOOK_URL=https://your-domain.com/max/webhook
```

### Параметры

| Параметр | Описание | По умолчанию |
|----------|----------|--------------|
| `MAX_API_TOKEN` | Токен бота MAX | - |
| `MAX_API_URL` | Базовый URL API | `https://platform-api.max.ru` |
| `MAX_USE_POLLING` | Использовать Long Polling | `true` |
| `MAX_WEBHOOK_URL` | URL для webhook (production) | - |

## 🚀 Запуск

### Режим Long Polling (для разработки)

```bash
# Убедитесь, что MAX_USE_POLLING=true
python main.py
```

Бот будет одновременно:
- Опрашивать Telegram
- Опрашивать MAX API (каждые 30 секунд)

### Режим Webhook (для production)

```bash
# Установите MAX_USE_POLLING=false
# Запустите FastAPI сервер
python max_webhook.py
```

**Команды для управления webhook:**

```bash
# Установить webhook
curl -X POST "http://localhost:8080/max/webhook/set?webhook_url=https://your-domain.com/max/webhook"

# Получить информацию
curl http://localhost:8080/max/webhook/info

# Удалить webhook
curl -X DELETE http://localhost:8080/max/webhook
```

## 📡 Доступные команды в MAX

| Команда | Описание |
|---------|----------|
| `/start` | Главное меню с кнопками |
| `/arrival` | Заезды на сегодня и завтра |
| `/spa` | Бронирования СПА на 3 дня |
| `/help` | Справка по командам |

## 🎹 Inline-клавиатура

Бот поддерживает кнопки MAX:

- **callback** — отправка события боту
- **link** — открыть ссылку
- **message** — отправить текстовое сообщение
- **request_contact** — запрос контакта
- **request_geo_location** — запрос геолокации

## 📝 Форматирование текста

Поддерживается **Markdown** и **HTML**:

```markdown
**жирный текст**
*курсив*
~~зачёркнутый~~
++подчёркнутый++
`моноширинный`
[ссылка](url)
```

## 🔧 Архитектура

```
┌─────────────────────────────────────────────────────────┐
│                     main.py                              │
│  ┌──────────────────┐  ┌────────────────────────────┐  │
│  │  Telegram Bot    │  │   MAX API Long Polling     │  │
│  │  (aiogram)       │  │   (asyncio loop)           │  │
│  └──────────────────┘  └────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
            ┌───────────────────────────────┐
            │   bot/handlers/max_messages   │
            │   (общая логика обработки)    │
            └───────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        ▼                   ▼                   ▼
┌───────────────┐  ┌─────────────────┐  ┌──────────────┐
│ bot/api/max   │  │ bot/api/litepms │  │ bot/api/...  │
│ (MAX API)     │  │ (LitePMS API)   │  │              │
└───────────────┘  └─────────────────┘  └──────────────┘
```

## 🛠️ Расширение функциональности

### Добавление новой команды

1. Добавьте обработчик в `bot/handlers/max_messages.py`:

```python
async def cmd_newcommand(self, message: MaxMessage):
    await self.client.send_message(
        chat_id=message.chat_id,
        text="Текст ответа",
        format_type="markdown"
    )
```

2. Зарегистрируйте в `_handle_command`:

```python
elif command == "/newcommand":
    await self.cmd_newcommand(message)
```

### Интеграция с существующими функциями

Используйте функции из `bot/api/litepms.py`:

```python
from bot.api.litepms import search_checkins, format_guest_name

bookings = await search_checkins("2025-02-20", "2025-02-21")
for b in bookings:
    guest = format_guest_name(b)
```

## 🐛 Отладка

### Включение логирования

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Проверка подключения

```bash
curl -H "Authorization: YOUR_TOKEN" \
     https://platform-api.max.ru/bots/me
```

### Логи

```bash
# Логи FastAPI
tail -f logs/service.log

# Логи MAX webhook
python max_webhook.py  # вывод в консоль
```

## 📊 Лимиты API

| Параметр | Значение |
|----------|----------|
| RPS (запросов в секунду) | 30 |
| Макс. кнопок в клавиатуре | 210 |
| Макс. кнопок в ряду | 7 |
| Макс. длина ссылки | 2048 символов |

## 🔒 Безопасность

- Токен передаётся только в заголовке `Authorization`
- Webhook работает только по HTTPS
- Поддерживаются самоподписанные сертификаты

## 📚 Документация

- [MAX API Documentation](https://dev.max.ru/docs-api)
- [Telegram Bot API](https://core.telegram.org/bots/api)
- [LitePMS API](API.md)
