@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo Starting Jarvis...
echo.

if exist "main.py" (
    py -3 main.py
) else (
    echo ERROR: main.py not found!
)

echo.
echo Jarvis stopped. Check the error above.
pause
