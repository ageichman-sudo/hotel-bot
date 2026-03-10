@echo off
chcp 65001 >nul
echo ========================================
echo   Просмотр логов бота (Ctrl+C для выхода)
echo ========================================
echo.

cd /d %~dp0

powershell -Command "Get-Content logs\service.log -Wait -Tail 50"
