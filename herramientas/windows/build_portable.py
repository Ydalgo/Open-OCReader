"""
Genera el paquete Portable (Todo preparado) para Windows x64:
  dist/Open_OCReader-Portable-win64/
  dist/Open_OCReader-Portable-win64.zip

Incluye:
  - Open_OCReader.exe (GUI Qt 6 lista sin Python instalado)
  - server/Open_OCReader_Server.exe (Servidor API REST + Web Móvil)
  - Iniciar.bat e Iniciar_Servidor.bat
  - bin/ (binarios llama.cpp para GPU Vulkan y CPU)
  - models/ (vacía por defecto para respetar el límite de 2 GB de GitHub Releases,
    o con modelos GGUF incluidos si se pasa --with-models)
  - ico/, samples/, docs/, LICENSE, SECURITY.md

Uso:
    python scripts/windows/build_portable.py
    python scripts/windows/build_portable.py --compiler pyinstaller --with-models
"""

import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE_DIR / "src"))

from open_ocreader.ai.runtime_manager import LlamaRuntimeManager


PORTABLE_INICIAR_BAT = """@echo off
cd /d "%~dp0"
start "" "%~dp0Open_OCReader.exe" %*
"""

PORTABLE_SERVIDOR_BAT = """@echo off
title Open OCReader - Servidor API REST + Web Movil (Portable)
cd /d "%~dp0"
set "SERVER_PORT=%~1"
if "%SERVER_PORT%"=="" set "SERVER_PORT=8000"
echo Iniciando Open OCReader Server en http://0.0.0.0:%SERVER_PORT% ...
"%~dp0server\\Open_OCReader_Server.exe" --host 0.0.0.0 --port %SERVER_PORT%
pause
"""

PORTABLE_README = """Open OCReader - Version Portable (Windows x64)
=============================================
1. No requiere instalar Python ni permisos de administrador.
2. Haz doble clic en "Open_OCReader.exe" o "Iniciar.bat" para abrir la aplicacion.
3. Haz doble clic en "Iniciar_Servidor.bat" para iniciar el servidor API REST + Web Movil.
4. La carpeta "bin/" ya incluye los motores llama.cpp (GPU Vulkan y CPU).
5. Si usas funciones de IA local (Manuscritos, Traduccion, Resumen, Chat) y no hay
   modelos en "models/", la aplicacion los descargara automaticamente la primera vez
   y los guardara aqui de forma 100% portable.
"""


def _copy_tree_contents(src: Path, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        target = dst / item.name
        if item.is_dir():
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)


def main():
    parser = argparse.ArgumentParser(description="Genera el paquete Open_OCReader-Portable-win64.zip")
    parser.add_argument(
        "--compiler",
        choices=["auto", "pyinstaller", "nuitka"],
        default="pyinstaller",
        help="Compilador para generar los ejecutables (por defecto: pyinstaller).",
    )
    parser.add_argument(
        "--with-models",
        action="store_true",
        help="Incluir también los modelos GGUF locales dentro de models/ (aumenta el .zip ~3-5 GB).",
    )
    parser.add_argument(
        "--no-zip",
        action="store_true",
        help="Generar solo la carpeta sin comprimir el archivo .zip final.",
    )
    args = parser.parse_args()

    dist_root = BASE_DIR / "dist"
    comp_root = BASE_DIR / "compilaciones"
    comp_root.mkdir(parents=True, exist_ok=True)
    gui_dist = dist_root / "Open_OCReader"
    srv_dist = dist_root / "Open_OCReader_Server"
    portable_dir = comp_root / "Open_OCReader-Portable-win64"

    if portable_dir.exists():
        shutil.rmtree(portable_dir, ignore_errors=True)
    portable_dir.mkdir(parents=True, exist_ok=True)

    # 1. Compilar GUI si no existe
    if not (gui_dist / "Open_OCReader.exe").exists():
        print("[1/4] Compilando Open_OCReader.exe...")
        rc = subprocess.run(
            [sys.executable, str(BASE_DIR / "herramientas" / "windows" / "build_exe.py"), "--target", "gui", "--compiler", args.compiler],
            cwd=str(BASE_DIR),
        ).returncode
        if rc != 0:
            sys.exit(rc)

    # 2. Compilar Servidor si no existe
    if not (srv_dist / "Open_OCReader_Server.exe").exists():
        print("\n[2/4] Compilando Open_OCReader_Server.exe...")
        rc = subprocess.run(
            [sys.executable, str(BASE_DIR / "herramientas" / "windows" / "build_exe.py"), "--target", "server", "--compiler", args.compiler],
            cwd=str(BASE_DIR),
        ).returncode
        if rc != 0:
            sys.exit(rc)

    # 3. Ensamblar carpeta portable
    print("\n[3/4] Ensamblando paquete portable...")
    _copy_tree_contents(gui_dist, portable_dir)
    _copy_tree_contents(srv_dist, portable_dir / "server")

    # Binarios llama.cpp (Vulkan + CPU)
    bin_dst = portable_dir / "binarios"
    bin_dst.mkdir(parents=True, exist_ok=True)
    for label, force_cpu in [("win-vulkan-x64", False), ("win-cpu-x64", True)]:
        local_bin = BASE_DIR / "binarios" / label
        if local_bin.exists() and any(local_bin.iterdir()):
            shutil.copytree(local_bin, bin_dst / label, dirs_exist_ok=True)
        else:
            try:
                rt = LlamaRuntimeManager(base_dir=BASE_DIR, force_cpu=force_cpu)
                exe_path = rt.ensure_llama_binary(progress_cb=print, force_cpu_fallback=force_cpu)
                shutil.copytree(exe_path.parent, bin_dst / exe_path.parent.name, dirs_exist_ok=True)
            except Exception as exc:
                print(f"[AVISO] No se pudo incluir binario {label}: {exc}")

    # Carpeta datos/modelos/
    models_dst = portable_dir / "datos" / "modelos"
    models_dst.mkdir(parents=True, exist_ok=True)
    if args.with_models and (BASE_DIR / "datos" / "modelos").exists():
        for gguf in (BASE_DIR / "datos" / "modelos").glob("*.gguf"):
            shutil.copy2(gguf, models_dst / gguf.name)

    # Recursos, muestras y documentación
    for folder in ("recursos", "docs"):
        src_f = BASE_DIR / folder
        if src_f.exists():
            shutil.copytree(src_f, portable_dir / folder, dirs_exist_ok=True)

    for doc_file in ("LICENSE", "SECURITY.md", "CHANGELOG.md"):
        src_doc = BASE_DIR / doc_file
        if src_doc.exists():
            shutil.copy2(src_doc, portable_dir / doc_file)

    (portable_dir / "Iniciar.bat").write_text(PORTABLE_INICIAR_BAT, encoding="utf-8")
    (portable_dir / "Iniciar_Servidor.bat").write_text(PORTABLE_SERVIDOR_BAT, encoding="utf-8")
    (portable_dir / "LEEME_PORTABLE.txt").write_text(PORTABLE_README, encoding="utf-8")

    # 4. Comprimir en ZIP
    if not args.no_zip:
        print("\n[4/4] Comprimiendo Open_OCReader-Portable-win64.zip ...")
        zip_base = comp_root / "Open_OCReader-Portable-win64"
        zip_path = Path(shutil.make_archive(str(zip_base), "zip", root_dir=str(comp_root), base_dir="Open_OCReader-Portable-win64"))
        h = hashlib.sha256()
        with open(zip_path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        (comp_root / "Open_OCReader-Portable-win64.zip.sha256").write_text(
            f"{h.hexdigest()}  {zip_path.name}\n", encoding="utf-8"
        )
        print(f"✓ Paquete Portable generado: {zip_path}")
    else:
        print(f"✓ Carpeta Portable generada: {portable_dir}")


if __name__ == "__main__":
    main()
