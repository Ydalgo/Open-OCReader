@echo off
REM Resuelve PYTHON_EXE y PYTHONW_EXE de forma solvente sin depender de Python preinstalado.
REM Uso: call "%~dp0scripts\windows\ensure_python.bat" [--install-deps] [--force-embed]

set "ROOT_DIR=%~dp0..\.."
for %%I in ("%ROOT_DIR%") do set "ROOT_DIR=%%~fI"

set "PYTHON_EXE="
set "PYTHONW_EXE="
set "PS_ARGS="

:parse_args
if "%~1"=="" goto done_args
if /I "%~1"=="--install-deps" set "PS_ARGS=%PS_ARGS% -InstallDeps"
if /I "%~1"=="--force-embed" set "PS_ARGS=%PS_ARGS% -ForceEmbed"
shift
goto parse_args
:done_args

REM Via rapida si ya existe Python embebido y no se pidio instalar dependencias
if "%PS_ARGS%"=="" (
    if exist "%ROOT_DIR%\runtime\python\python.exe" (
        set "PYTHON_EXE=%ROOT_DIR%\runtime\python\python.exe"
        if exist "%ROOT_DIR%\runtime\python\pythonw.exe" (
            set "PYTHONW_EXE=%ROOT_DIR%\runtime\python\pythonw.exe"
        ) else (
            set "PYTHONW_EXE=%ROOT_DIR%\runtime\python\python.exe"
        )
        exit /b 0
    )
)

for /f "usebackq tokens=1,* delims==" %%A in (`powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0bootstrap_python.ps1" -ProjectRoot "%ROOT_DIR%" %PS_ARGS%`) do (
    if "%%A"=="PYTHON_EXE" set "PYTHON_EXE=%%B"
)

if "%PYTHON_EXE%"=="" (
    echo [ERROR] No se pudo localizar ni aprovisionar Python 3.10-3.12.
    exit /b 1
)

for %%F in ("%PYTHON_EXE%") do set "PY_DIR=%%~dpF"
if exist "%PY_DIR%pythonw.exe" (
    set "PYTHONW_EXE=%PY_DIR%pythonw.exe"
) else (
    set "PYTHONW_EXE=%PYTHON_EXE%"
)
exit /b 0
