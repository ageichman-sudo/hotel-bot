# Интеграция с MAX Messenger

## 📋 Обзор

Бот поддерживает работу с мессенджером **MAX** (platform-api.max.ru) параллельно
с Telegram, в одном процессе (`main.py`). Реализация построена на библиотеке
[maxapi](https://pypi.org/project/maxapi/) — она даёт API, аналогичный aiogram
(`Router`/`Dispatcher`, фильтры, FSM), поэтому обработчики в
`bot/max/handlers.py` выглядят почти так же, как в `bot/handlers/`.

## 🔐 Получение токена

1. Создайте бота в MAX (аналог BotFather для MAX).
2. Получите API токен в настройках бота.
3. Добавьте токен в `.env`.

## ⚙️ Настройка

### Переменные окружения

```env
MAX_API_TOKEN=your_max_api_token_here
MAX_USE_POLLING=true
```

| Параметр          | Описание                              | По умолчанию |
|-------------------|----------------------------------------|--------------|
| `MAX_API_TOKEN`   | Токен бота MAX                         | —            |
| `MAX_USE_POLLING` | Запускать MAX-бота в режиме polling    | `true`       |

Если `MAX_API_TOKEN` не задан — MAX-бот просто не инициализируется, Telegram-бот
при этом продолжает работать как обычно.

## 🚀 Запуск

```bash
python main.py
```

Telegram и MAX опрашиваются как две независимые asyncio-задачи. Если один канал
падает (невалидный токен, сетевая ошибка), это не влияет на другой — у каждого
свой цикл переподключения с задержкой (`RESTART_DELAY`, до `MAX_RESTART_ATTEMPTS`
попыток).

## 📡 Доступные команды в MAX

| Команда     | Описание                                                    |
|-------------|--------------------------------------------------------------|
| `/start`    | Главное меню с кнопками                                     |
| `/arrival`  | Заезды на сегодня и завтра                                   |
| `/spa`      | Бронирования СПА на 3 дня                                    |
| `/summary`  | Сводка за сегодня: загрузка, заезды/выезды, СПА, касса, сертификаты, задачи |
| `/sales`    | Продажи по статье «допы» с выбором даты через календарь       |
| `/help`     | Справка по командам                                          |

## 🔧 Архитектура

```
┌─────────────────────────────────────────────────────────┐
│                     main.py                              │
│  ┌──────────────────┐  ┌────────────────────────────┐  │
│  │  Telegram Bot    │  │   MAX Bot (maxapi)          │  │
│  │  (aiogram)       │  │   (polling)                  │  │
│  └──────────────────┘  └────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
            ┌───────────────────────────────┐
            │   bot/handlers/finance.py      │
            │   build_summary_text() —       │
            │   общий отчёт для Telegram,    │
            │   MAX и вечерней рассылки      │
            └───────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        ▼                   ▼                   ▼
┌───────────────┐  ┌─────────────────┐  ┌──────────────┐
│ bot/max/      │  │ bot/api/litepms │  │ bot/gift/... │
│ (MAX API)     │  │ (LitePMS API)   │  │ (сертификаты)│
└───────────────┘  └─────────────────┘  └──────────────┘
```

## 🛠️ Расширение функциональности

Добавьте обработчик в `bot/max/handlers.py`:

```python
@router.message_created(Command('newcommand'))
async def cmd_newcommand(event: MessageCreated):
    await event.message.answer("Текст ответа", parse_mode=ParseMode.MARKDOWN)
```

Обработчики регистрируются декоратором сразу на `router` (это `maxapi.Router`),
который подключается к общему `Dispatcher` в `main.py` через `include_routers`.

Используйте функции из `bot/api/litepms.py` так же, как в Telegram-хендлерах:

```python
from bot.api.litepms import search_checkins, format_guest_name

bookings = await search_checkins("2025-02-20", "2025-02-21")
for b in bookings:
    guest = format_guest_name(b)
```

## 🐛 Отладка

Логи пишутся в `logs/bot.log` и `logs/error.log`. Ошибки авторизации MAX API
(например, невалидный токен) видны как `403` от `platform-api.max.ru` — бот
повторяет попытку каждые `RESTART_DELAY` секунд, не заваливая API запросами.

## 📊 Лимиты API

| Параметр                    | Значение |
|------------------------------|----------|
| RPS (запросов в секунду)     | 30       |
| Макс. кнопок в клавиатуре    | 210      |
| Макс. кнопок в ряду          | 7        |
| Макс. длина ссылки           | 2048 символов |

## 📚 Документация

- [maxapi на PyPI](https://pypi.org/project/maxapi/)
- [MAX API Documentation](https://dev.max.ru/docs-api)
- [Telegram Bot API](https://core.telegram.org/bots/api)
- [LitePMS API](API.md)
