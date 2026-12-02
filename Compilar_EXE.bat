@echo off
chcp 65001 >nul
title Compilar Open OCReader (.exe)
cd /d "%~dp0"

echo ================================================================
echo   Compilador de Open OCReader a archivo ejecutable (.exe)
echo ================================================================
echo.

call "%~dp0herramientas\windows\ensure_python.bat"
if errorlevel 1 (
    pause
    exit /b 1
)

set "PYTHONPATH=%~dp0src;%PYTHONPATH%"
"%PYTHON_EXE%" -c "import open_ocreader, PySide6" >nul 2>&1
if errorlevel 1 (
    echo [1/2] Instalando dependencias base...
    call "%~dp0herramientas\windows\ensure_python.bat" --install-deps
    if errorlevel 1 (
        pause
        exit /b 1
    )
)

"%PYTHON_EXE%" -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    "%PYTHON_EXE%" -c "import nuitka" >nul 2>&1
    if errorlevel 1 (
        echo [Compilador] Instalando PyInstaller...
        "%PYTHON_EXE%" -m pip install pyinstaller --no-warn-script-location
    )
)

echo Usando Python: %PYTHON_EXE%
echo.
"%PYTHON_EXE%" "%~dp0herramientas\windows\build_exe.py" %*

echo.
echo Presiona cualquier tecla para cerrar esta ventana...
pause >nul
