"""
Resolución de rutas multiusuario y compatible con instalaciones en C:\\Program Files\\ (MSI)
así como modo portable (USB / carpeta local) y código fuente.

Regla de permisos en Windows (Estandar de Proyectos):
  - Modo portable / desarrollo (carpeta escribible):
      * binarios/          -> ejecutables externos (llama.cpp)
      * datos/modelos/     -> modelos GGUF locales
      * datos/cache/       -> cache SQLite AST
      * datos/logs/        -> logs de aplicacion y servidor
      * datos/config/      -> configuracion local (server.env)
      * (con respaldo de lectura si existen rutas heredadas bin/, models/, logs/, cache/, config/)
  - Modo instalado vía MSI (C:\\Program Files\\Open OCReader\\, solo lectura para usuarios estándar):
      * Datos compartidos de solo lectura: busca primero en C:\\ProgramData\\Open OCReader\\
        (binarios/, datos/modelos/ o heredadas bin/, models/) y si el usuario descarga modelos
        nuevos sin privilegios de administrador, usa %LOCALAPPDATA%\\Open OCReader\\.
      * Datos escribibles por usuario: siempre en %LOCALAPPDATA%\\Open OCReader\\datos\\{logs,cache,config}.
  - Variable de entorno OPEN_OCREADER_DATA_DIR: permite a un administrador fijar una ruta personalizada.
"""

import os
import sys
from pathlib import Path


def _is_dir_writable(directory: Path) -> bool:
    """Comprueba de forma segura si el usuario actual tiene permiso de escritura en un directorio."""
    try:
        directory.mkdir(parents=True, exist_ok=True)
        probe = directory / f".write_test_{os.getpid()}"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True
    except Exception:
        return False


def get_app_base_dir() -> Path:
    """Devuelve la carpeta raíz donde reside el ejecutable o el repositorio fuente."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent.parent


def get_user_data_dir() -> Path:
    """
    Devuelve el directorio escribible para datos de usuario (logs, cache, descargas sin admin).
    Funciona para cualquier usuario estándar de Windows independientemente de sus permisos.
    """
    env_dir = os.environ.get("OPEN_OCREADER_DATA_DIR", "").strip()
    if env_dir:
        p = Path(env_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    base = get_app_base_dir()
    if _is_dir_writable(base):
        return base

    # Instalación en Program Files u otra ruta de solo lectura -> usar carpeta del usuario
    if sys.platform == "win32":
        local_app = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        user_dir = Path(local_app) / "Open OCReader"
    elif sys.platform == "darwin":
        user_dir = Path.home() / "Library" / "Application Support" / "Open OCReader"
    else:
        xdg = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
        user_dir = Path(xdg) / "open-ocreader"

    user_dir.mkdir(parents=True, exist_ok=True)
    return user_dir


def get_shared_programdata_dir() -> Path:
    """Carpeta compartida de máquina donde el instalador MSI deposita bin/ y models/ para todos los usuarios."""
    if sys.platform == "win32":
        prog_data = os.environ.get("PROGRAMDATA", r"C:\ProgramData")
        return Path(prog_data) / "Open OCReader"
    return Path("/var/lib/open-ocreader")


def get_cache_dir() -> Path:
    """Devuelve la carpeta escribible para cachés SQLite (`datos/cache/`)."""
    d = get_user_data_dir() / "datos" / "cache"
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_config_dir() -> Path:
    """Devuelve la carpeta escribible para configuración local (`datos/config/`)."""
    d = get_user_data_dir() / "datos" / "config"
    d.mkdir(parents=True, exist_ok=True)
    return d


def resolve_asset_dir(folder_name: str) -> Path:
    """
    Resuelve la ruta efectiva de activos locales ('binarios' o 'modelos') con compatibilidad total:
      1. OPEN_OCREADER_DATA_DIR/<subpath> (si existe variable de entorno).
      2. <app_base_dir>/<subpath> si existe y contiene ficheros (modo portable / dev).
      3. <ProgramData>/Open OCReader/<subpath> si el instalador MSI lo aprovisionó para todos los usuarios.
      4. Rutas heredadas (`bin/`, `models/`) si ya contenían ficheros de una instalación previa.
      5. <user_data_dir>/<subpath> (siempre escribible para descargas bajo demanda sin permisos admin).
    """
    norm = folder_name.strip().lower()
    if norm in ("bin", "binarios"):
        rel_primary = Path("binarios")
        rel_legacy = Path("bin")
    elif norm in ("models", "modelos", "datos/modelos"):
        rel_primary = Path("datos") / "modelos"
        rel_legacy = Path("models")
    else:
        rel_primary = Path(folder_name)
        rel_legacy = Path(folder_name)

    env_dir = os.environ.get("OPEN_OCREADER_DATA_DIR", "").strip()
    if env_dir:
        return Path(env_dir) / rel_primary

    base = get_app_base_dir()
    candidates = [
        base / rel_primary,
        base / rel_legacy,
    ]
    # Soporte para ejecutar desde dist/Open_OCReader/ o compilaciones/ en desarrollo
    if base.parent.name in ("dist", "compilaciones"):
        candidates.extend([
            base.parent.parent / rel_primary,
            base.parent.parent / rel_legacy,
        ])

    shared_root = get_shared_programdata_dir()
    candidates.extend([
        shared_root / rel_primary,
        shared_root / rel_legacy,
    ])

    for cand in candidates:
        if cand.exists() and any(cand.iterdir()):
            return cand

    # Si el directorio base es escribible (modo portable/dev), usar ruta estándar primaria
    if _is_dir_writable(base):
        return base / rel_primary

    # En instalación MSI de solo lectura sin aprovisionamiento previo -> %LOCALAPPDATA%\Open OCReader
    return get_user_data_dir() / rel_primary
