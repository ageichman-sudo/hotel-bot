# Тестовые скрипты для hotel-bot

## Кассовые операции (LitePMS API)

| Файл | Описание |
|------|----------|
| `test_cash_feb21.py` | Вывод операций по кассе за 21 февраля |
| `test_cash_feb15.py` | Вывод операций по кассе за 15 февраля |
| `test_cash_correct_format.py` | Тест с правильным форматом YYYY-MM-DD |
| `test_cash_debug.py` | Отладочный тест кассы |
| `test_api_raw.py` | Прямой вызов getCashboxTransaction с полным JSON |
| `test_api_direct.py` | Прямой запрос к API |
| `test_api_full.py` | Полный тест API (отель, номера, касса) |
| `test_api_structure.py` | Проверка структуры ответа API |

## Даты и форматы

| Файл | Описание |
|------|----------|
| `test_date_format.py` | Тест форматов даты (ISO vs DD-MM-YYYY) |
| `test_dates_api.py` | Проверка API за разные даты |
| `test_other_months.py` | Тест за январь и март 2026 |

## MAX Messenger API

| Файл | Описание |
|------|----------|
| `test_max_api.py` | Тестирование MAX API (бот, подписки) |
| `test_max_arrival.py` | Тест команды /arrival в MAX |

## Другие

| Файл | Описание |
|------|----------|
| `test_arrival.py` | Тест команды /arrival (LitePMS) |
| `test_income_structure.py` | Проверка структуры income в транзакциях |
| `test_sales_api.py` | Тестирование API для /sales3 |
| `test_cash2.py` | Старый тест кассы |
| `litepms_curl_examples.sh` | Примеры curl запросов к LitePMS API |

---

## Быстрый запуск

```bash
# Кассовые операции за 21 февраля
python test/test_cash_feb21.py

# Прямой вызов API
python test/test_api_raw.py

# Тест MAX API
python test/test_max_api.py

# curl примеры (Linux/Mac)
bash test/litepms_curl_examples.sh
```

## Примеры curl для Windows

```powershell
# PowerShell
$body = @{
    login = "myhills_bot"
    hash = "cde8cef09f689c63c5c27303362baecc"
    from_date = "2026-02-15"
    to_date = "2026-02-15"
}
Invoke-RestMethod -Uri "https://litepms.ru/api/getCashboxTransaction" -Method Post -Body $body | ConvertTo-Json -Depth 10
```
