@echo off
chcp 65001 >nul
cd /d "%~dp0"

REM 1. Modo Portable o compilado en raiz
if exist "%~dp0Open_OCReader.exe" (
    start "" "%~dp0Open_OCReader.exe" %*
    exit /b 0
)

REM 2. Modo compilado en dist/
if exist "%~dp0dist\Open_OCReader\Open_OCReader.exe" (
    start "" "%~dp0dist\Open_OCReader\Open_OCReader.exe" %*
    exit /b 0
)

REM 3. Modo codigo fuente / Python embebido (si falta entorno o deps, instala automaticamente)
call "%~dp0herramientas\windows\ensure_python.bat"
if errorlevel 1 (
    pause
    exit /b 1
)

set "PYTHONPATH=%~dp0src;%PYTHONPATH%"
"%PYTHON_EXE%" -c "import importlib.util, sys; sys.exit(0 if (importlib.util.find_spec('PySide6') and importlib.util.find_spec('open_ocreader')) else 1)" >nul 2>&1
if errorlevel 1 (
    echo [Open OCReader] Primera ejecucion: instalando dependencias necesarias...
    call "%~dp0herramientas\windows\ensure_python.bat" --install-deps
    if errorlevel 1 (
        pause
        exit /b 1
    )
)

start "" "%PYTHONW_EXE%" "%~dp0src\Open_OCReader.pyw" %*
