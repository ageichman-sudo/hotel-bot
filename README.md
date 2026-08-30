hotel-bot/
├── .env                          # 🔐 Переменные окружения (токены, логины, ID)
├── .gitignore                    # 📦 Игнорируемые файлы для Git
├── requirements.txt              # 🧩 Зависимости Python
├── main.py                       # 🚀 Точка входа: запуск Telegram- и MAX-бота, вечерний отчёт
├── README.md                     # 📖 Документация проекта
├── DEVELOPMENT.md                # 🛠 Руководство по локальной разработке
├── CODE_OF_CONDUCT.md            # 🤝 Кодекс поведения
├── logs/                         # 📝 Логи работы бота (создаются автоматически)
│   ├── bot.log
│   └── error.log
├── tasks.db                      # 🗃️ Локальная база данных (задачи, сертификаты)
├── .github/                      # 🛡 Файлы конфигурации GitHub
│   ├── workflows/                # 🔄 Автоматические действия GitHub Actions
│   │   └── python-app.yml        # 🐍 Конфигурация CI для Python приложения
│   ├── CONTRIBUTING.md           # 🤝 Как внести вклад в проект
│   ├── SECURITY.md               # 🔒 Политика безопасности
│   ├── FUNDING.yml               # 💰 Способы поддержки проекта
│   ├── ISSUE_TEMPLATE/           # 📝 Шаблоны для создания Issue
│   │   ├── bug_report.md         # 🐛 Шаблон для сообщения об ошибке
│   │   └── feature_request.md    # ✨ Шаблон для запроса новой функции
│   └── PULL_REQUEST_TEMPLATE.md  # 🔄 Шаблон для Pull Request
├── bot/
│   ├── __init__.py               # 🧱 Инициализация пакета bot
│   ├── config.py                 # ⚙️ Настройки бота (чтение .env, константы)
│   ├── cache.py                  # 🔄 Кэширование данных (номера, справочники)
│   ├── handlers/                 # 🎮 Обработчики команд Telegram
│   │   ├── __init__.py
│   │   ├── base.py               # 🏠 Главное меню, /start
│   │   ├── bookings.py           # 📅 /arrival, /spa
│   │   ├── finance.py            # 💰 /sales, /cash, /summary — сводка за день
│   │   ├── tasks.py              # ✅ /task, /done, /tasks — система задач
│   │   └── cleaning_report.py    # 🧼 /cleaning_report — отчеты об уборке
│   ├── api/                      # 🔌 Интеграция с внешними API
│   │   ├── __init__.py
│   │   └── litepms.py            # 🏨 Работа с Lite PMS API
│   ├── max/                      # 💬 MAX Messenger (библиотека maxapi)
│   │   ├── __init__.py
│   │   ├── bot.py                # Инициализация и polling MAX-бота
│   │   └── handlers.py           # Обработчики команд MAX
│   ├── gift/                     # 🎁 Подарочные сертификаты
│   │   ├── certificate_generator.py
│   │   ├── db.py                 # SQLite-хранилище сертификатов
│   │   └── handlers.py           # Команды создания/проверки сертификата
│   └── utils/                    # 🛠 Вспомогательные функции
│       ├── __init__.py
│       ├── db.py                 # 🗄 Работа с SQLite (задачи)
│       ├── permissions.py        # 🔐 Система ролей и прав доступа
│       └── scheduler.py          # 🕒 Вечерний автоматический отчёт

## GitHub Integration Features

This repository includes several GitHub integration features to facilitate collaboration and maintain code quality:

### GitHub Actions
- Automated testing and linting on every push and pull request
- Continuous integration pipeline for Python applications
- Code quality checks using flake8

### Contribution Guidelines
- Standardized contribution process
- Code style guidelines
- Pull request templates

### Issue Templates
- Bug report template
- Feature request template
- Consistent issue formatting

### Community Standards
- Code of Conduct
- Security policy
- Funding options

### Development Support
- Detailed setup instructions in DEVELOPMENT.md
- Proper documentation for local development

To contribute to this project, please follow the guidelines in [CONTRIBUTING.md](.github/CONTRIBUTING.md).