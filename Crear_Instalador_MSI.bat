@echo off
chcp 65001 >nul
title Open OCReader - Generador de Instalador Empresarial Offline (.msi)
cd /d "%~dp0"

echo ====================================================================
echo   Open OCReader - Kit de Despliegue Empresarial (.msi + offline_repo)
echo ====================================================================
echo.

call "%~dp0herramientas\windows\ensure_python.bat"
if errorlevel 1 (
    pause
    exit /b 1
)

set "PYTHONPATH=%~dp0src;%PYTHONPATH%"
"%PYTHON_EXE%" -c "import open_ocreader, PySide6, huggingface_hub" >nul 2>&1
if errorlevel 1 (
    echo [1/3] Instalando dependencias base...
    call "%~dp0herramientas\windows\ensure_python.bat" --install-deps
    if errorlevel 1 (
        pause
        exit /b 1
    )
)

"%PYTHON_EXE%" -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo [Compilador] Instalando PyInstaller...
    "%PYTHON_EXE%" -m pip install pyinstaller --no-warn-script-location
)

echo Usando Python: %PYTHON_EXE%
echo.
"%PYTHON_EXE%" "%~dp0herramientas\windows\build_msi.py" --with-offline-repo %*
echo.
pause
