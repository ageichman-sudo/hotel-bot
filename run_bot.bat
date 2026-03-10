@echo off
chcp 65001 >nul
echo ========================================
echo   Запуск Telegram бота с логированием
echo ========================================
echo.

cd /d %~dp0

echo [%DATE% %TIME%] Запуск бота...
echo.

venv\Scripts\python.exe -u main.py

echo.
echo [%DATE% %TIME%] Бот остановлен
pause
