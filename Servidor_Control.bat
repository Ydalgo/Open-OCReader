@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "CMD=%~1"
set "ARG2=%~2"
if "%CMD%"=="" goto menu

:dispatch
set "PFLAG="
if /I "%ARG2%"=="--https" set "PFLAG=--profile https"
if /I "%CMD%"=="start" (
    docker compose %PFLAG% up -d
    echo Web Movil/PWA: http://localhost:8000/app
    exit /b %errorlevel%
)
if /I "%CMD%"=="stop" (
    docker compose --profile https --profile tls down
    exit /b %errorlevel%
)
if /I "%CMD%"=="restart" (
    docker compose %PFLAG% restart
    exit /b %errorlevel%
)
if /I "%CMD%"=="status" (
    docker compose ps
    exit /b %errorlevel%
)
if /I "%CMD%"=="logs" (
    docker compose logs -f --tail=100
    exit /b %errorlevel%
)
if /I "%CMD%"=="update" (
    docker compose %PFLAG% pull || docker compose %PFLAG% build
    docker compose %PFLAG% up -d
    exit /b %errorlevel%
)
if /I "%CMD%"=="key" (
    if exist "datos\config\server.env" (type "datos\config\server.env") else (echo Aun no existe datos\config\server.env)
    exit /b 0
)

:menu
echo ============================================================
echo   Open OCReader - Control Rapido de Servidor Docker
echo ============================================================
echo   1. Iniciar servidor (HTTP puerto 8000)
echo   2. Iniciar servidor con HTTPS automatico para moviles (Caddy 8443)
echo   3. Parar servidor
echo   4. Reiniciar servidor
echo   5. Ver estado y logs
echo   6. Actualizar servidor (sin perder datos\modelos\ ni datos\config\)
echo   7. Mostrar clave API guardada (datos\config\server.env)
echo.
set /p "OPT=Elige una opcion (1-7): "
if "%OPT%"=="1" set "CMD=start" & set "ARG2=" & goto dispatch
if "%OPT%"=="2" set "CMD=start" & set "ARG2=--https" & goto dispatch
if "%OPT%"=="3" set "CMD=stop" & goto dispatch
if "%OPT%"=="4" set "CMD=restart" & goto dispatch
if "%OPT%"=="5" set "CMD=status" & goto dispatch
if "%OPT%"=="6" set "CMD=update" & goto dispatch
if "%OPT%"=="7" set "CMD=key" & goto dispatch
pause
