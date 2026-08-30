# Development Setup Guide

This guide explains how to set up the Hotel Booking Management Bot for local development.

## Prerequisites

- Python 3.10 or higher
- Git
- Access to Lite PMS API
- A Telegram bot token (via [@BotFather](https://t.me/BotFather)) and/or a MAX bot token

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/hotel-bot.git
   cd hotel-bot
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   ```

   Activate it:
   - On Linux/Mac: `source venv/bin/activate`
   - On Windows: `venv\Scripts\activate`

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

Create a `.env` file in the root directory with the following variables:

```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
LITEPMS_LOGIN=your_litepms_login_here
LITEPMS_API_KEY=your_litepms_api_key_here
ADMIN_CHAT_ID=your_admin_chat_id
CLEANING_REPORTS_CHANNEL_ID=your_cleaning_reports_channel_id
CLEANING_ZONES=Zone1:123;Zone2:456
ARRIVAL_CATEGORIES=Category1,Category2

# MAX Messenger (опционально — если не задан, MAX-бот просто не стартует)
MAX_API_TOKEN=your_max_bot_token
MAX_USE_POLLING=true

# Вечерний отчёт (загрузка, заезды/выезды, касса, сертификаты, задачи)
DAILY_REPORT_TIME=21:00
DAILY_REPORT_CHAT_ID=your_report_chat_id  # по умолчанию ADMIN_CHAT_ID
```

## Running the Bot

Start the bot with:
```bash
python main.py
```

Telegram и MAX запускаются как независимые задачи в одном процессе: сбой одного
канала (например, невалидный токен) не останавливает другой — каждый уходит в
собственный цикл переподключения с задержкой.

## Database Initialization

The bot will automatically create the `tasks.db` SQLite database when first run
(задачи персонала и подарочные сертификаты).

## Troubleshooting

### Common Issues

- **Bot not responding**: Check that your Telegram bot token is correct and the bot is properly configured in BotFather
- **Lite PMS connection issues**: Verify your login credentials and API key
- **MAX bot not responding**: Verify `MAX_API_TOKEN` is correct; check `logs/error.log` for `403`/auth errors from `platform-api.max.ru`

### Logs

Check the `logs/` directory for application logs.
