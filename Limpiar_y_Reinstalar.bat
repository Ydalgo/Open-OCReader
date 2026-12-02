@echo off
chcp 65001 >nul
title Open OCReader - Limpiar y Reinstalar
cd /d "%~dp0"

echo ================================================================
echo   Open OCReader - Limpieza completa y reinstalacion limpia
echo ================================================================
echo.

echo [1/2] Cerrando posibles procesos en segundo plano...
taskkill /F /T /IM Open_OCReader.exe >nul 2>nul
taskkill /F /T /IM Open_OCReader_Server.exe >nul 2>nul
taskkill /F /T /IM llama-server.exe >nul 2>nul
timeout /t 1 /nobreak >nul

call "%~dp0herramientas\windows\ensure_python.bat"
if errorlevel 1 (
    pause
    exit /b 1
)

set "PYTHONPATH=%~dp0src;%PYTHONPATH%"
echo [2/2] Ejecutando limpieza profunda y reinstalacion...
"%PYTHON_EXE%" "%~dp0src\ocr_tool.py" --clean-reinstall
echo.
echo Listo! Si quieres volver a generar el .exe, ejecuta Compilar_EXE.bat
pause
