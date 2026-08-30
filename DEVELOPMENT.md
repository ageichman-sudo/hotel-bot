# Development Setup Guide

This guide explains how to set up the Hotel Booking Management Bot for local development.

## Prerequisites

- Python 3.10 or higher
- Git
- Access to Lite PMS API
- Ollama (optional, for AI features)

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
USE_LOCAL_AI=true  # Set to false to disable AI features
OLLAMA_MODEL=qwen:1.8b
OLLAMA_URL=http://localhost:11434
ADMIN_CHAT_ID=your_admin_chat_id
CLEANING_REPORTS_CHANNEL_ID=your_cleaning_reports_channel_id
CLEANING_ZONES=Zone1:123;Zone2:456
ARRIVAL_CATEGORIES=Category1,Category2

# Вечерний отчёт (загрузка, заезды/выезды, касса, сертификаты, задачи)
DAILY_REPORT_TIME=21:00
DAILY_REPORT_CHAT_ID=your_report_chat_id  # по умолчанию ADMIN_CHAT_ID
```

## Running the Bot

Start the bot with:
```bash
python main.py
```

## Setting Up Ollama (Optional)

If you want to use the AI features:

1. Install Ollama from https://ollama.ai
2. Pull the required model:
   ```bash
   ollama pull qwen:1.8b
   ```
3. Make sure Ollama is running on the default port (11434)

## Database Initialization

The bot will automatically create the `tasks.db` SQLite database when first run.

## Troubleshooting

### Common Issues

- **Bot not responding**: Check that your Telegram bot token is correct and the bot is properly configured in BotFather
- **Lite PMS connection issues**: Verify your login credentials and API key
- **AI features not working**: Ensure Ollama is running and the correct model is pulled

### Logs

Check the `logs/` directory for application logs.