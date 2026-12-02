@echo off
chcp 65001 >nul
title Open OCReader - Instalador Automatico (Windows)
cd /d "%~dp0"

echo ====================================================================
echo   Open OCReader - Instalacion Completa (Sin Python Requerido)
echo ====================================================================
echo.
echo [1/2] Comprobando / preparando Python 3.12 embebido y dependencias...
call "%~dp0herramientas\windows\ensure_python.bat" --force-embed --install-deps
if errorlevel 1 (
    echo.
    echo [ERROR] No se pudo completar la instalacion.
    pause
    exit /b 1
)

echo.
echo [2/2] Verificando paquete open_ocreader...
set "PYTHONPATH=%~dp0src;%PYTHONPATH%"
"%PYTHON_EXE%" -c "import open_ocreader; print('Open OCReader v' + open_ocreader.__version__ + ' listo!')"
if errorlevel 1 (
    echo [ERROR] Fallo la verificacion del entorno.
    pause
    exit /b 1
)

echo.
echo ====================================================================
echo   Instalacion completada con exito!
echo   - Usa Iniciar.bat para abrir la aplicacion de escritorio.
echo   - Usa Iniciar_Servidor.bat para abrir el servidor API + Web Movil.
echo ====================================================================
echo.
pause
