@echo off
chcp 65001 >nul
title Open OCReader - Servidor API REST + Web Movil
cd /d "%~dp0"

set "SERVER_PORT=%~1"
if "%SERVER_PORT%"=="" (
    if not "%OPEN_OCREADER_PORT%"=="" (
        set "SERVER_PORT=%OPEN_OCREADER_PORT%"
    ) else (
        set "SERVER_PORT=8000"
    )
)

if exist "%~dp0Open_OCReader_Server.exe" (
    echo Iniciando Open OCReader Server en http://0.0.0.0:%SERVER_PORT% ...
    "%~dp0Open_OCReader_Server.exe" --host 0.0.0.0 --port %SERVER_PORT%
    pause
    exit /b 0
)

if exist "%~dp0dist\Open_OCReader_Server\Open_OCReader_Server.exe" (
    echo Iniciando Open OCReader Server en http://0.0.0.0:%SERVER_PORT% ...
    "%~dp0dist\Open_OCReader_Server\Open_OCReader_Server.exe" --host 0.0.0.0 --port %SERVER_PORT%
    pause
    exit /b 0
)

call "%~dp0herramientas\windows\ensure_python.bat"
if errorlevel 1 (
    pause
    exit /b 1
)

set "PYTHONPATH=%~dp0src;%PYTHONPATH%"
"%PYTHON_EXE%" -c "import fastapi, uvicorn, open_ocreader" >nul 2>&1
if errorlevel 1 (
    echo [Open OCReader] Instalando dependencias del servidor...
    call "%~dp0herramientas\windows\ensure_python.bat" --install-deps
    if errorlevel 1 (
        pause
        exit /b 1
    )
)

echo Iniciando Open OCReader API Server en http://0.0.0.0:%SERVER_PORT% ...
"%PYTHON_EXE%" "%~dp0src\ocr_server.py" --host 0.0.0.0 --port %SERVER_PORT%
pause
