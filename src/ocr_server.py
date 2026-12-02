#!/usr/bin/env python3
"""
Open OCReader - Modo Servidor API REST endurecido (TLS 1.3, API Key, SIEM).

Uso:
    python src/ocr_server.py
    python src/ocr_server.py --host 0.0.0.0 --port 8443 --ssl-certfile cert.pem --ssl-keyfile key.pem
"""

import argparse
import os
import socket
import ssl
import sys
from pathlib import Path
import uvicorn

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from open_ocreader.logger import setup_logging
from open_ocreader.paths import get_user_data_dir
from open_ocreader.security import generate_token


def _get_lan_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"


def _load_or_persist_api_key() -> tuple[str, bool]:
    """Carga OPEN_OCREADER_API_KEY desde datos/config/server.env o la genera y persiste."""
    from open_ocreader.paths import get_config_dir
    env_file = get_config_dir() / "server.env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if line.startswith("OPEN_OCREADER_API_KEY="):
                val = line.split("=", 1)[1].strip().strip('"').strip("'")
                if val:
                    return val, False

    generated = generate_token()
    env_file.parent.mkdir(parents=True, exist_ok=True)
    existing = env_file.read_text(encoding="utf-8", errors="ignore") if env_file.exists() else ""
    new_lines = [l for l in existing.splitlines() if not l.strip().startswith("OPEN_OCREADER_API_KEY=")]
    new_lines.append(f"OPEN_OCREADER_API_KEY={generated}")
    env_file.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    if os.name == "posix":
        try:
            os.chmod(env_file, 0o600)
        except Exception:
            pass
    return generated, True


def main():
    parser = argparse.ArgumentParser(
        prog="ocr_server",
        description="Open OCReader API Server endurecido (FastAPI + Uvicorn + TLS 1.3)",
    )
    default_host = os.environ.get("OPEN_OCREADER_HOST", "127.0.0.1")
    default_port = int(os.environ.get("OPEN_OCREADER_PORT", "8000"))

    parser.add_argument("--host", default=default_host, help=f"Dirección de escucha (por defecto: {default_host}).")
    parser.add_argument("--port", type=int, default=default_port, help=f"Puerto HTTP/HTTPS (por defecto: {default_port}).")
    parser.add_argument("--api-key", default=None, help="Clave API (o variable OPEN_OCREADER_API_KEY).")
    parser.add_argument("--ssl-certfile", default=None, help="Ruta al certificado TLS (.pem/.crt) para HTTPS.")
    parser.add_argument("--ssl-keyfile", default=None, help="Ruta a la clave privada TLS (.pem/.key) para HTTPS.")
    args = parser.parse_args()

    logger = setup_logging()

    is_external = args.host not in {"127.0.0.1", "localhost", "::1"}
    if args.api_key:
        os.environ["OPEN_OCREADER_API_KEY"] = args.api_key
    elif is_external and not os.environ.get("OPEN_OCREADER_API_KEY"):
        persisted_key, is_new = _load_or_persist_api_key()
        os.environ["OPEN_OCREADER_API_KEY"] = persisted_key
        print("=" * 70)
        print(f"[SEGURIDAD] Clave API {'generada y guardada en datos/config/server.env' if is_new else 'cargada de datos/config/server.env'}:")
        print(f"            {persisted_key}")
        print("[SEGURIDAD] Envíala en 'X-API-Key' o usa el enlace de emparejamiento móvil /pair.")
        print("=" * 70)

    has_tls = bool(args.ssl_certfile and args.ssl_keyfile)
    if is_external and not has_tls:
        logger.warning("Servidor escuchando en red externa sin TLS directo. Usa --ssl-certfile/--ssl-keyfile o proxy inverso TLS 1.3.")
        print("[AVISO ENS/CCN-CERT] Escuchando fuera de localhost sin TLS. En producción usa Caddy HTTPS o herramientas/deploy/nginx_tls13.conf.")

    scheme = "https" if has_tls else "http"
    lan_ip = _get_lan_ip() if is_external else args.host
    logger.info(f"Iniciando servidor API REST en {scheme}://{args.host}:{args.port} (TLS={has_tls})")
    print(f"[Open OCReader Server] Web Móvil / PWA: {scheme}://{lan_ip}:{args.port}/app")
    print(f"[Open OCReader Server] Documentación Swagger UI: {scheme}://{lan_ip}:{args.port}/docs")

    uvicorn_kwargs = {
        "host": args.host,
        "port": args.port,
        "log_level": "info",
    }
    if has_tls:
        uvicorn_kwargs["ssl_certfile"] = args.ssl_certfile
        uvicorn_kwargs["ssl_keyfile"] = args.ssl_keyfile
        uvicorn_kwargs["ssl_version"] = ssl.PROTOCOL_TLS_SERVER

    uvicorn.run("open_ocreader.server.api:app", **uvicorn_kwargs)


if __name__ == "__main__":
    main()
