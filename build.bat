@echo off
chcp 65001 >nul
echo ======================================
echo  Сборка Калькулятора в один .exe файл
echo ======================================

cd /d "%~dp0"

echo [1/2] Установка зависимостей...
python -m pip install -r requirements.txt
if errorlevel 1 (echo Ошибка установки зависимостей & pause & exit /b 1)

echo [2/2] Сборка .exe через PyInstaller...
python -m PyInstaller --noconfirm --onefile --windowed --name Calculator --add-data "templates;templates" --hidden-import pystray --hidden-import PIL --hidden-import waitress app.py
if errorlevel 1 (echo Ошибка сборки & pause & exit /b 1)

echo.
echo Готово! Файл находится в папке dist\Calculator.exe
pause