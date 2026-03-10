# curl-запросы к LitePMS API
# Используйте эти команды в терминале (Linux/Mac) или PowerShell (Windows)

# =============================================================================
# 1. Получить кассовые операции за 15 февраля 2026
# =============================================================================
curl -X POST "https://litepms.ru/api/getCashboxTransaction" ^
  -H "Content-Type: application/x-www-form-urlencoded" ^
  -d "login=myhills_bot" ^
  -d "hash=cde8cef09f689c63c5c27303362baecc" ^
  -d "from_date=2026-02-15" ^
  -d "to_date=2026-02-15"

# =============================================================================
# 2. Получить кассовые операции за 21 февраля 2026
# =============================================================================
curl -X POST "https://litepms.ru/api/getCashboxTransaction" ^
  -H "Content-Type: application/x-www-form-urlencoded" ^
  -d "login=myhills_bot" ^
  -d "hash=cde8cef09f689c63c5c27303362baecc" ^
  -d "from_date=2026-02-21" ^
  -d "to_date=2026-02-21"

# =============================================================================
# 3. Получить кассовые операции за период (01-20 февраля 2026)
# =============================================================================
curl -X POST "https://litepms.ru/api/getCashboxTransaction" ^
  -H "Content-Type: application/x-www-form-urlencoded" ^
  -d "login=myhills_bot" ^
  -d "hash=cde8cef09f689c63c5c27303362baecc" ^
  -d "from_date=2026-02-01" ^
  -d "to_date=2026-02-20"

# =============================================================================
# 4. Получить информацию об отеле (проверка подключения)
# =============================================================================
curl -X GET "https://litepms.ru/api/getHotelInfo?login=myhills_bot&hash=cde8cef09f689c63c5c27303362baecc"

# =============================================================================
# 5. Получить кассовые операции с фильтром по статье доходов (9534)
# =============================================================================
curl -X POST "https://litepms.ru/api/getCashboxTransaction" ^
  -H "Content-Type: application/x-www-form-urlencoded" ^
  -d "login=myhills_bot" ^
  -d "hash=cde8cef09f689c63c5c27303362baecc" ^
  -d "from_date=2026-02-01" ^
  -d "to_date=2026-02-28" ^
  -d "income_id=9534"

# =============================================================================
# 6. Получить кассовые операции (красивый вывод с jq)
# =============================================================================
# curl -X POST "https://litepms.ru/api/getCashboxTransaction" ^
#   -H "Content-Type: application/x-www-form-urlencoded" ^
#   -d "login=myhills_bot" ^
#   -d "hash=cde8cef09f689c63c5c27303362baecc" ^
#   -d "from_date=2026-02-15" ^
#   -d "to_date=2026-02-15" ^
# | jq '.data[] | {date, price, comment, income}'

# =============================================================================
# PowerShell версия (для Windows)
# =============================================================================
# $body = @{
#     login = "myhills_bot"
#     hash = "cde8cef09f689c63c5c27303362baecc"
#     from_date = "2026-02-15"
#     to_date = "2026-02-15"
# }
# Invoke-RestMethod -Uri "https://litepms.ru/api/getCashboxTransaction" -Method Post -Body $body | ConvertTo-Json -Depth 10
