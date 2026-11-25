"""
API REST endurecida de Open OCReader basada en FastAPI.

Controles de seguridad integrados:
  - Autenticación por API Key (X-API-Key / Authorization: Bearer) en tiempo constante.
  - CORS restrictivo por defecto (solo localhost; configurable vía OPEN_OCREADER_CORS_ORIGINS).
  - Limitación de tasa (Rate Limiting) en memoria por IP cliente (anti-DoS).
  - Límite estricto de tamaño de subida en streaming (100 MB máx., HTTP 413).
  - Validación de extensión, firma mágica y directorios temporales privados (0700).
  - Cabeceras de seguridad HTTP (X-Content-Type-Options, X-Frame-Options, Cache-Control).
  - Respuestas de error saneadas (sin fugar rutas internas ni trazas al cliente).
"""

import hashlib
import hmac
import ipaddress
import os
import secrets
import shutil
import threading
import time
import uuid
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Deque, Dict, Optional
from fastapi import BackgroundTasks, Cookie, Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response

from .. import __version__
from ..converter import DocumentConverter
from ..document_loader import DocumentLoader
from ..engine import OCREngine
from ..formats.docx_builder import _group_boxes_into_lines
from ..logger import get_logger
from ..security import (
    MAX_INPUT_FILE_BYTES,
    SecurityError,
    constant_time_equals,
    iter_safe_lines,
    private_temp_dir,
    sanitize_filename,
    validate_input_file,
)

logger = get_logger("server.api")

# Rate limiter en memoria: máximo 30 peticiones por minuto por IP (ampliable por env)
_RATE_LIMIT_MAX_REQS = int(os.environ.get("OPEN_OCREADER_RATE_LIMIT", "60"))
_RATE_LIMIT_WINDOW_S = 60.0
_rate_buckets: Dict[str, Deque[float]] = defaultdict(deque)

# Control de concurrencia IA (evita OOM si varios móviles consultan a la vez) + descarga por inactividad
_AI_LOCK = threading.Lock()
_AI_QUEUE_COUNT = 0
_AI_QUEUE_LOCK = threading.Lock()
_LAST_AI_ACTIVITY = time.monotonic()
_IDLE_UNLOAD_MINUTES = int(os.environ.get("OPEN_OCREADER_IDLE_UNLOAD_MINUTES", "15"))

# Cola de trabajos asíncronos (evita cortes en móviles si se bloquea la pantalla)
_JOB_EXECUTOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="ocr_job")
_JOBS: Dict[str, Dict[str, Any]] = {}
_JOBS_LOCK = threading.Lock()
_JOB_TTL_SECONDS = 1800

# Códigos de emparejamiento rápido de un solo uso para móviles (/pair?code=...)
_PAIR_CODES: Dict[str, float] = {}
_SESSION_COOKIE_NAME = "open_ocreader_session"


def _make_session_token(api_key: str) -> str:
    nonce = secrets.token_hex(8)
    sig = hmac.new(api_key.encode("utf-8"), nonce.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{nonce}.{sig}"


def _verify_session_token(token: Optional[str], api_key: str) -> bool:
    if not token or "." not in token:
        return False
    nonce, sig = token.split(".", 1)
    expected = hmac.new(api_key.encode("utf-8"), nonce.encode("utf-8"), hashlib.sha256).hexdigest()
    return constant_time_equals(sig, expected)


def _is_ip_allowed(client_ip: str) -> bool:
    raw = os.environ.get("OPEN_OCREADER_ALLOWED_SUBNETS", "").strip()
    if not raw:
        return True
    try:
        ip_obj = ipaddress.ip_address(client_ip)
    except ValueError:
        return False
    for net_str in raw.split(","):
        net_str = net_str.strip()
        if not net_str:
            continue
        try:
            if ip_obj in ipaddress.ip_network(net_str, strict=False):
                return True
        except ValueError:
            continue
    return False


def _purge_expired_jobs() -> None:
    now = time.monotonic()
    expired = []
    with _JOBS_LOCK:
        for jid, job in list(_JOBS.items()):
            if now - job.get("updated_at", now) > _JOB_TTL_SECONDS:
                expired.append(jid)
                temp_dir = job.get("temp_dir")
                if temp_dir:
                    _cleanup_paths(Path(temp_dir))
                _JOBS.pop(jid, None)


def _start_idle_unloader() -> None:
    if _IDLE_UNLOAD_MINUTES <= 0:
        return

    def _watcher():
        while True:
            time.sleep(60)
            try:
                if time.monotonic() - _LAST_AI_ACTIVITY >= _IDLE_UNLOAD_MINUTES * 60:
                    from ..ai import LlamaRuntimeManager
                    rt = LlamaRuntimeManager.get_instance()
                    if rt.is_server_running():
                        logger.info(f"[API] Liberando RAM/VRAM de llama-server tras {_IDLE_UNLOAD_MINUTES} min de inactividad.")
                        rt.stop_server()
            except Exception:
                pass

    t = threading.Thread(target=_watcher, daemon=True, name="ai_idle_unloader")
    t.start()


def _cleanup_paths(*paths: Path):
    for p in paths:
        try:
            if p.is_dir():
                shutil.rmtree(p, ignore_errors=True)
            elif p.exists():
                p.unlink(missing_ok=True)
        except Exception:
            pass


def _save_upload_to_temp(upload: UploadFile) -> Path:
    """Guarda el fichero subido en un directorio temporal privado (0700) limitando el tamaño en streaming."""
    temp_dir = private_temp_dir(prefix="open_ocreader_api_")
    safe_name = sanitize_filename(upload.filename or "documento.bin")
    dest = temp_dir / safe_name

    total = 0
    try:
        with open(dest, "wb") as buffer:
            while True:
                chunk = upload.file.read(256 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_INPUT_FILE_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail=f"El fichero supera el tamaño máximo permitido ({MAX_INPUT_FILE_BYTES // (1024**2)} MB).",
                    )
                buffer.write(chunk)
        validate_input_file(dest)
        return dest
    except HTTPException:
        _cleanup_paths(temp_dir)
        raise
    except SecurityError as se:
        _cleanup_paths(temp_dir)
        raise HTTPException(status_code=400, detail=str(se))
    except Exception as e:
        _cleanup_paths(temp_dir)
        logger.exception(f"[API] Error guardando upload: {e}")
        raise HTTPException(status_code=500, detail="Error interno al recibir el fichero.")


def _extract_document_text(file_path: Path, handwriting: bool = False, force_ocr: bool = False) -> str:
    text, _stats = DocumentLoader.extract_text_smart(
        str(file_path),
        handwriting=handwriting,
        force_ocr=force_ocr,
    )
    return text[:250_000].strip()


def _is_pdf_tools_disabled() -> bool:
    return os.environ.get("OPEN_OCREADER_DISABLE_PDF_TOOLS", "").strip().lower() in {"1", "true", "yes"}


def _verify_api_key(
    x_api_key: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    open_ocreader_session: Optional[str] = Cookie(default=None),
) -> None:
    """Valida la clave API (cabecera o cookie HttpOnly de sesión) si OPEN_OCREADER_API_KEY está configurada."""
    expected = os.environ.get("OPEN_OCREADER_API_KEY", "").strip()
    if not expected:
        return

    if open_ocreader_session and _verify_session_token(open_ocreader_session, expected):
        return

    provided = x_api_key
    if not provided and authorization and authorization.lower().startswith("bearer "):
        provided = authorization[7:].strip()

    if not provided or not constant_time_equals(provided, expected):
        raise HTTPException(status_code=401, detail="No autorizado: clave API inválida o ausente.")


def create_app() -> FastAPI:
    api = FastAPI(
        title="Open OCReader API",
        description="API REST 100% local y endurecida para digitalización OCR fiel e IA documental (Qwen3-VL).",
        version=__version__,
    )

    # CORS restrictivo por defecto (solo localhost); ampliable explícitamente por variable de entorno
    raw_origins = os.environ.get("OPEN_OCREADER_CORS_ORIGINS", "http://127.0.0.1,http://localhost")
    allowed_origins = [o.strip() for o in raw_origins.split(",") if o.strip()]

    api.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "X-API-Key", "Content-Type"],
    )

    @api.middleware("http")
    async def security_and_rate_limit_middleware(request: Request, call_next):
        # Soporte seguro para proxy inverso Nginx (L-01): Usar X-Real-IP si la conexión procede de 127.0.0.1
        client_ip = request.client.host if request.client else "unknown"
        if client_ip in ("127.0.0.1", "::1", "localhost") or os.environ.get("OPEN_OCREADER_TRUST_PROXY", "").strip().lower() in ("1", "true", "yes"):
            x_real = request.headers.get("X-Real-IP")
            x_forwarded = request.headers.get("X-Forwarded-For")
            if x_real:
                client_ip = x_real.strip()
            elif x_forwarded:
                client_ip = x_forwarded.split(",")[0].strip()

        now = time.monotonic()
        if not _is_ip_allowed(client_ip):
            return JSONResponse(status_code=403, content={"detail": "Acceso denegado por política de subred."})

        bucket = _rate_buckets[client_ip]
        while bucket and now - bucket[0] > _RATE_LIMIT_WINDOW_S:
            bucket.popleft()
        if len(bucket) >= _RATE_LIMIT_MAX_REQS:
            return JSONResponse(
                status_code=429,
                content={"detail": "Demasiadas solicitudes. Inténtalo de nuevo en unos segundos."},
            )
        bucket.append(now)

        # Purga periódica para evitar fugas de memoria en DDoS con IPs aleatorias
        if len(_rate_buckets) > 1000:
            stale = [ip for ip, b in _rate_buckets.items() if not b or (now - b[-1] > _RATE_LIMIT_WINDOW_S * 2)]
            for ip in stale:
                _rate_buckets.pop(ip, None)

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    _start_idle_unloader()

    @api.get("/", response_class=HTMLResponse, include_in_schema=False)
    @api.get("/app", response_class=HTMLResponse, include_in_schema=False)
    def mobile_web_ui():
        """Sirve la interfaz web accesible 100% offline para móviles y red local."""
        from .web_ui import WEB_UI_HTML
        return HTMLResponse(content=WEB_UI_HTML)

    @api.get("/manifest.webmanifest", include_in_schema=False)
    def pwa_manifest():
        return JSONResponse(
            {
                "name": "Open OCReader",
                "short_name": "OCReader",
                "start_url": "/app",
                "display": "standalone",
                "background_color": "#f4f6f9",
                "theme_color": "#1a5fb4",
                "icons": [{"src": "/icon.png", "sizes": "256x256", "type": "image/png"}],
            },
            media_type="application/manifest+json",
        )

    @api.get("/sw.js", include_in_schema=False)
    def pwa_service_worker():
        js = (
            "const CACHE='ocreader-v1';\n"
            "self.addEventListener('install',e=>{self.skipWaiting();});\n"
            "self.addEventListener('activate',e=>{e.waitUntil(self.clients.claim());});\n"
            "self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;});\n"
        )
        return Response(content=js, media_type="application/javascript")

    @api.get("/icon.png", include_in_schema=False)
    def app_icon_png():
        from ..gui_common import resolve_ico_dir
        ico_dir = resolve_ico_dir()
        if ico_dir and (ico_dir / "Open_OCReader.png").exists():
            return FileResponse(str(ico_dir / "Open_OCReader.png"), media_type="image/png")
        raise HTTPException(status_code=404, detail="Icono no encontrado")

    @api.post("/api/v1/auth/session")
    def create_auth_session(request: Request, api_key: str = Form("")):
        expected = os.environ.get("OPEN_OCREADER_API_KEY", "").strip()
        if expected and not constant_time_equals(api_key.strip(), expected):
            raise HTTPException(status_code=401, detail="Clave API incorrecta.")
        resp = JSONResponse({"authenticated": True})
        if expected:
            resp.set_cookie(
                key=_SESSION_COOKIE_NAME,
                value=_make_session_token(expected),
                httponly=True,
                samesite="strict",
                secure=(request.url.scheme == "https"),
                max_age=86400 * 7,
            )
        return resp

    @api.post("/api/v1/auth/logout")
    def logout_session():
        resp = JSONResponse({"authenticated": False})
        resp.delete_cookie(_SESSION_COOKIE_NAME)
        return resp

    @api.post("/api/v1/auth/pair-code", dependencies=[Depends(_verify_api_key)])
    def create_pair_code():
        now = time.monotonic()
        for k, exp in list(_PAIR_CODES.items()):
            if exp < now:
                _PAIR_CODES.pop(k, None)
        code = secrets.token_urlsafe(12)
        _PAIR_CODES[code] = now + 300
        return {"code": code, "expires_in": 300, "pair_path": f"/pair?code={code}"}

    @api.get("/pair", include_in_schema=False)
    def pair_mobile_device(request: Request, code: str = ""):
        expected = os.environ.get("OPEN_OCREADER_API_KEY", "").strip()
        exp = _PAIR_CODES.pop(code.strip(), None)
        if not exp or exp < time.monotonic():
            raise HTTPException(status_code=401, detail="Código de emparejamiento inválido o caducado.")
        resp = RedirectResponse(url="/app", status_code=302)
        if expected:
            resp.set_cookie(
                key=_SESSION_COOKIE_NAME,
                value=_make_session_token(expected),
                httponly=True,
                samesite="strict",
                secure=(request.url.scheme == "https"),
                max_age=86400 * 7,
            )
        return resp

    @api.get("/api/v1/health")
    def health_check(
        x_api_key: Optional[str] = Header(default=None),
        authorization: Optional[str] = Header(default=None),
        open_ocreader_session: Optional[str] = Cookie(default=None),
    ):
        expected_key = os.environ.get("OPEN_OCREADER_API_KEY", "").strip()
        is_auth = False
        if not expected_key:
            is_auth = True
        elif open_ocreader_session and _verify_session_token(open_ocreader_session, expected_key):
            is_auth = True
        else:
            provided = x_api_key
            if not provided and authorization and authorization.lower().startswith("bearer "):
                provided = authorization[7:].strip()
            if provided and constant_time_equals(provided, expected_key):
                is_auth = True

        if not is_auth:
            # L-01: Sin autenticación previa devolver estrictamente solo status y version
            return {
                "status": "ok",
                "version": __version__,
            }

        from ..ai import LlamaRuntimeManager
        rt = LlamaRuntimeManager.get_instance()
        return {
            "status": "ok",
            "version": __version__,
            "auth_required": bool(expected_key),
            "pdf_tools_enabled": not _is_pdf_tools_disabled(),
            "hardware": {
                "os": rt.hw.os_name,
                "arch": rt.hw.arch,
                "backend": rt.hw.backend,
                "cpu_cores": rt.hw.cpu_cores,
                "ram_total_gb": rt.hw.ram_total_gb,
                "has_vulkan": rt.hw.has_vulkan,
                "ai_tier": rt.tier.tier_name,
                "vlm_model": rt.tier.vlm_label,
                "embed_model": rt.tier.embed_label,
            },
            "ai_models_ready": rt.is_models_present(),
        }

    @api.get("/api/v1/governance", dependencies=[Depends(_verify_api_key)])
    def governance_report():
        from ..governance import collect_governance_data
        return JSONResponse(collect_governance_data())

    @api.post("/api/v1/convert", dependencies=[Depends(_verify_api_key)])
    def convert_document(
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        format: str = Form("pdf"),
        force_ocr: bool = Form(False),
        compression: str = Form("high"),
        grayscale: bool = Form(False),
    ):
        fmt = format.lower().lstrip(".")
        if fmt not in DocumentConverter.SUPPORTED_FORMATS:
            raise HTTPException(
                status_code=400,
                detail=f"Formato '{format}' no soportado. Válidos: {', '.join(sorted(DocumentConverter.SUPPORTED_FORMATS))}",
            )

        in_path = _save_upload_to_temp(file)
        ext = "pdf" if fmt == "pdfa" else fmt
        out_path = in_path.parent / f"{in_path.stem}_ocr.{ext}"
        background_tasks.add_task(_cleanup_paths, in_path.parent)

        try:
            logger.info(f"[API] Convirtiendo '{in_path.name}' -> {fmt}")
            DocumentConverter().convert(
                str(in_path),
                str(out_path),
                fmt,
                verbose=False,
                force_ocr=force_ocr,
                pdf_compression=compression,
                grayscale=grayscale,
            )
            return FileResponse(
                path=str(out_path),
                filename=out_path.name,
                media_type="application/octet-stream",
            )
        except SecurityError as se:
            raise HTTPException(status_code=400, detail=str(se))
        except Exception as e:
            logger.exception(f"[API] Error en conversión: {e}")
            raise HTTPException(status_code=500, detail="Error interno al convertir el documento.")

    @api.post("/api/v1/ai/transcribe", dependencies=[Depends(_verify_api_key)])
    def ai_transcribe(
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        handwriting: bool = Form(False),
    ):
        in_path = _save_upload_to_temp(file)
        background_tasks.add_task(_cleanup_paths, in_path.parent)
        try:
            text = _extract_document_text(in_path, handwriting=handwriting)
            return JSONResponse({"filename": in_path.name, "handwriting_mode": handwriting, "text": text})
        except SecurityError as se:
            raise HTTPException(status_code=400, detail=str(se))
        except Exception as e:
            logger.exception(f"[API] Error en transcribe: {e}")
            raise HTTPException(status_code=500, detail="Error interno al transcribir el documento.")

    @api.post("/api/v1/ai/summarize", dependencies=[Depends(_verify_api_key)])
    def ai_summarize(
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        handwriting: bool = Form(False),
        lang: str = Form("es"),
    ):
        from ..ai import DocumentQA, LlamaRuntimeManager
        from ..i18n import get_llm_language_name
        in_path = _save_upload_to_temp(file)
        background_tasks.add_task(_cleanup_paths, in_path.parent)
        try:
            text = _extract_document_text(in_path, handwriting=handwriting)
            summary = DocumentQA(LlamaRuntimeManager.get_instance()).summarize(
                text, response_lang=get_llm_language_name(lang)
            )
            return JSONResponse({"filename": in_path.name, "lang": lang, "summary": summary})
        except SecurityError as se:
            raise HTTPException(status_code=400, detail=str(se))
        except Exception as e:
            logger.exception(f"[API] Error en summarize: {e}")
            raise HTTPException(status_code=500, detail="Error interno al resumir el documento.")

    @api.post("/api/v1/ai/easy-read", dependencies=[Depends(_verify_api_key)])
    def ai_easy_read(
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        handwriting: bool = Form(False),
        lang: str = Form("es"),
    ):
        from ..ai import DocumentQA, LlamaRuntimeManager
        from ..i18n import get_llm_language_name
        in_path = _save_upload_to_temp(file)
        background_tasks.add_task(_cleanup_paths, in_path.parent)
        try:
            text = _extract_document_text(in_path, handwriting=handwriting)
            easy = DocumentQA(LlamaRuntimeManager.get_instance()).summarize_easy_read(
                text, response_lang=get_llm_language_name(lang)
            )
            return JSONResponse({"filename": in_path.name, "lang": lang, "easy_read": easy})
        except SecurityError as se:
            raise HTTPException(status_code=400, detail=str(se))
        except Exception as e:
            logger.exception(f"[API] Error en easy-read: {e}")
            raise HTTPException(status_code=500, detail="Error interno adaptando el documento a Lectura Fácil.")

    @api.post("/api/v1/ai/translate", dependencies=[Depends(_verify_api_key)])
    def ai_translate(
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        target_lang: str = Form("Español"),
        handwriting: bool = Form(False),
    ):
        from ..ai import DocumentTranslator, LlamaRuntimeManager
        in_path = _save_upload_to_temp(file)
        background_tasks.add_task(_cleanup_paths, in_path.parent)
        try:
            text = _extract_document_text(in_path, handwriting=handwriting)
            translation = DocumentTranslator(LlamaRuntimeManager.get_instance()).translate(
                text, target_lang=target_lang
            )
            return JSONResponse({"filename": in_path.name, "target_lang": target_lang, "translation": translation})
        except SecurityError as se:
            raise HTTPException(status_code=400, detail=str(se))
        except Exception as e:
            logger.exception(f"[API] Error en translate: {e}")
            raise HTTPException(status_code=500, detail="Error interno al traducir el documento.")

    @api.post("/api/v1/ai/translate-document", dependencies=[Depends(_verify_api_key)])
    def ai_translate_document(
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        format: str = Form("docx"),
        target_lang: str = Form("Español"),
        source_lang: str = Form("auto"),
        preserve_layout: bool = Form(True),
        compression: str = Form("high"),
        grayscale: bool = Form(False),
        force_ocr: bool = Form(False),
        handwriting: bool = Form(False),
    ):
        fmt = format.lower().lstrip(".")
        if fmt not in DocumentConverter.SUPPORTED_FORMATS:
            raise HTTPException(
                status_code=400,
                detail=f"Formato '{format}' no soportado. Válidos: {', '.join(sorted(DocumentConverter.SUPPORTED_FORMATS))}",
            )
        in_path = _save_upload_to_temp(file)
        ext = "pdf" if fmt == "pdfa" else fmt
        safe_tag = "".join(c for c in target_lang.lower() if c.isalnum())[:10] or "trad"
        out_path = in_path.parent / f"{in_path.stem}_traducido_{safe_tag}.{ext}"
        background_tasks.add_task(_cleanup_paths, in_path.parent)
        try:
            logger.info(f"[API] Traduciendo documento '{in_path.name}' -> '{target_lang}' ({fmt})")
            DocumentConverter().translate_document(
                input_path=str(in_path),
                output_path=str(out_path),
                output_format=fmt,
                target_lang=target_lang,
                source_lang=source_lang,
                preserve_layout=preserve_layout,
                pdf_compression=compression,
                grayscale=grayscale,
                force_ocr=force_ocr,
                handwriting=handwriting,
                verbose=False,
            )
            return FileResponse(
                path=str(out_path),
                filename=out_path.name,
                media_type="application/octet-stream",
            )
        except SecurityError as se:
            raise HTTPException(status_code=400, detail=str(se))
        except Exception as e:
            logger.exception(f"[API] Error en translate-document: {e}")
            raise HTTPException(status_code=500, detail="Error interno al traducir el documento completo.")

    @api.post("/api/v1/ai/anonymize", dependencies=[Depends(_verify_api_key)])
    def ai_anonymize(
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        mask_style: str = Form("tags"),
        use_llm: bool = Form(True),
        handwriting: bool = Form(False),
    ):
        from ..ai import DocumentAnonymizer, LlamaRuntimeManager
        if mask_style not in {"tags", "blocks"}:
            raise HTTPException(status_code=400, detail="mask_style debe ser 'tags' o 'blocks'.")
        in_path = _save_upload_to_temp(file)
        background_tasks.add_task(_cleanup_paths, in_path.parent)
        try:
            rt = LlamaRuntimeManager.get_instance()
            effective_llm = use_llm and rt.tier.vlm_enabled
            text = _extract_document_text(in_path, handwriting=handwriting)
            anonymized = DocumentAnonymizer(rt).anonymize(
                text, mask_style=mask_style, use_llm=effective_llm
            )
            return JSONResponse({
                "filename": in_path.name,
                "used_llm": effective_llm,
                "anonymized_text": anonymized,
            })
        except SecurityError as se:
            raise HTTPException(status_code=400, detail=str(se))
        except Exception as e:
            logger.exception(f"[API] Error en anonymize: {e}")
            raise HTTPException(status_code=500, detail="Error interno al anonimizar el documento.")

    @api.post("/api/v1/ai/ask", dependencies=[Depends(_verify_api_key)])
    def ai_ask(
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        question: str = Form(...),
        handwriting: bool = Form(False),
        lang: str = Form("es"),
        export_format: Optional[str] = Form(None),
    ):
        from datetime import datetime
        from ..ai import DocumentQA, LlamaRuntimeManager
        from ..ai.multi_doc_chat import ChatTurnRecord
        from ..formats.conversation_exporter import (
            SUPPORTED_CONVERSATION_EXPORT_FORMATS,
            export_conversation_with_references,
        )
        from ..i18n import get_llm_language_name

        if len(question) > 2000:
            raise HTTPException(status_code=400, detail="La pregunta supera el límite de 2000 caracteres.")

        exp_fmt = export_format.lower().lstrip(".") if export_format else None
        if exp_fmt and exp_fmt not in SUPPORTED_CONVERSATION_EXPORT_FORMATS:
            raise HTTPException(
                status_code=400,
                detail=f"export_format '{export_format}' no soportado. Válidos: {', '.join(SUPPORTED_CONVERSATION_EXPORT_FORMATS)}",
            )

        in_path = _save_upload_to_temp(file)
        background_tasks.add_task(_cleanup_paths, in_path.parent)
        try:
            text = _extract_document_text(in_path, handwriting=handwriting)
            answer, refs = DocumentQA(LlamaRuntimeManager.get_instance()).ask_with_references(
                text,
                question,
                response_lang=get_llm_language_name(lang),
                file_name=in_path.name,
            )
            if exp_fmt:
                ext = "pdf" if exp_fmt == "pdfa" else exp_fmt
                out_path = in_path.parent / f"{in_path.stem}_consulta.{ext}"
                turn = ChatTurnRecord(
                    question=question,
                    answer=answer,
                    references=refs,
                    timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                )
                export_conversation_with_references(
                    turns=[turn],
                    output_path=str(out_path),
                    output_format=exp_fmt,
                    title=f"Consulta y Referencias Literales — {in_path.name}",
                    documents_summary=[f"[DOC-1] {in_path.name}"],
                )
                return FileResponse(
                    path=str(out_path),
                    filename=out_path.name,
                    media_type="application/octet-stream",
                )

            return JSONResponse({
                "filename": in_path.name,
                "lang": lang,
                "question": question,
                "answer": answer,
                "references": [
                    {
                        "doc_id": r.doc_id,
                        "ref_id": r.ref_id,
                        "file_name": r.file_name,
                        "section_path": r.section_path,
                        "literal_text": r.literal_text,
                    }
                    for r in refs
                ],
            })
        except SecurityError as se:
            raise HTTPException(status_code=400, detail=str(se))
        except Exception as e:
            logger.exception(f"[API] Error en ask: {e}")
            raise HTTPException(status_code=500, detail="Error interno al procesar la pregunta.")

    @api.post("/api/v1/jobs", dependencies=[Depends(_verify_api_key)])
    def submit_async_job(
        file: UploadFile = File(...),
        action: str = Form(...),
        format: str = Form("pdf"),
        compression: str = Form("high"),
        force_ocr: bool = Form(False),
        grayscale: bool = Form(False),
        handwriting: bool = Form(False),
        lang: str = Form("es"),
        target_lang: str = Form("Español"),
        source_lang: str = Form("auto"),
        preserve_layout: bool = Form(True),
        question: str = Form(""),
        mask_style: str = Form("tags"),
        use_llm: bool = Form(True),
    ):
        """Encola un trabajo de OCR o IA asíncrono (ideal para navegadores móviles)."""
        _purge_expired_jobs()
        valid_actions = {"convert", "translate_doc", "transcribe", "summarize", "easy_read", "translate", "anonymize", "ask"}
        if action not in valid_actions:
            raise HTTPException(status_code=400, detail=f"Acción '{action}' no soportada.")

        in_path = _save_upload_to_temp(file)
        job_id = uuid.uuid4().hex
        is_ai = action != "convert" or handwriting

        with _AI_QUEUE_LOCK:
            q_pos = _AI_QUEUE_COUNT if is_ai else 0

        with _JOBS_LOCK:
            _JOBS[job_id] = {
                "job_id": job_id,
                "action": action,
                "status": "queued",
                "queue_position": q_pos,
                "temp_dir": str(in_path.parent),
                "result_type": None,
                "result_json": None,
                "result_file": None,
                "error": None,
                "updated_at": time.monotonic(),
            }

        def _run_job():
            global _AI_QUEUE_COUNT, _LAST_AI_ACTIVITY
            try:
                if is_ai:
                    with _AI_QUEUE_LOCK:
                        _AI_QUEUE_COUNT += 1
                    _AI_LOCK.acquire()
                    _LAST_AI_ACTIVITY = time.monotonic()

                with _JOBS_LOCK:
                    if job_id in _JOBS:
                        _JOBS[job_id]["status"] = "running"
                        _JOBS[job_id]["updated_at"] = time.monotonic()

                if action == "convert":
                    fmt = format.lower().lstrip(".")
                    ext = "pdf" if fmt == "pdfa" else fmt
                    out_p = in_path.parent / f"{in_path.stem}_ocr.{ext}"
                    DocumentConverter().convert(
                        str(in_path), str(out_p), fmt, verbose=False,
                        force_ocr=force_ocr, pdf_compression=compression, grayscale=grayscale,
                    )
                    res_type, res_json, res_file = "file", None, str(out_p)
                elif action == "translate_doc":
                    fmt = format.lower().lstrip(".")
                    ext = "pdf" if fmt == "pdfa" else fmt
                    safe_tag = "".join(c for c in target_lang.lower() if c.isalnum())[:10] or "trad"
                    out_p = in_path.parent / f"{in_path.stem}_traducido_{safe_tag}.{ext}"
                    DocumentConverter().translate_document(
                        input_path=str(in_path), output_path=str(out_p), output_format=fmt,
                        target_lang=target_lang, source_lang=source_lang, preserve_layout=preserve_layout,
                        pdf_compression=compression, grayscale=grayscale, force_ocr=force_ocr,
                        handwriting=handwriting, verbose=False,
                    )
                    res_type, res_json, res_file = "file", None, str(out_p)
                else:
                    from ..ai import DocumentAnonymizer, DocumentQA, DocumentTranslator, LlamaRuntimeManager
                    from ..i18n import get_llm_language_name
                    rt = LlamaRuntimeManager.get_instance()
                    text = _extract_document_text(in_path, handwriting=handwriting)
                    res_type, res_file = "json", None
                    if action == "transcribe":
                        res_json = {"text": text}
                    elif action == "summarize":
                        res_json = {"summary": DocumentQA(rt).summarize(text, response_lang=get_llm_language_name(lang))}
                    elif action == "easy_read":
                        res_json = {"easy_read": DocumentQA(rt).summarize_easy_read(text, response_lang=get_llm_language_name(lang))}
                    elif action == "translate":
                        res_json = {"translation": DocumentTranslator(rt).translate(text, target_lang=target_lang)}
                    elif action == "anonymize":
                        eff = use_llm and rt.tier.vlm_enabled
                        res_json = {"anonymized_text": DocumentAnonymizer(rt).anonymize(text, mask_style=mask_style, use_llm=eff)}
                    elif action == "ask":
                        ans, refs = DocumentQA(rt).ask_with_references(
                            text, question, response_lang=get_llm_language_name(lang), file_name=in_path.name
                        )
                        res_json = {
                            "answer": ans,
                            "references": [
                                {"doc_id": r.doc_id, "ref_id": r.ref_id, "file_name": r.file_name, "section_path": r.section_path, "literal_text": r.literal_text}
                                for r in refs
                            ],
                        }

                with _JOBS_LOCK:
                    if job_id in _JOBS:
                        _JOBS[job_id].update({
                            "status": "done",
                            "result_type": res_type,
                            "result_json": res_json,
                            "result_file": res_file,
                            "updated_at": time.monotonic(),
                        })
            except Exception as exc:
                logger.exception(f"[API] Error en job {job_id} ({action}): {exc}")
                with _JOBS_LOCK:
                    if job_id in _JOBS:
                        _JOBS[job_id].update({
                            "status": "error",
                            "error": str(exc),
                            "updated_at": time.monotonic(),
                        })
            finally:
                if is_ai:
                    _LAST_AI_ACTIVITY = time.monotonic()
                    with _AI_QUEUE_LOCK:
                        _AI_QUEUE_COUNT = max(0, _AI_QUEUE_COUNT - 1)
                    _AI_LOCK.release()

        _JOB_EXECUTOR.submit(_run_job)
        return {"job_id": job_id, "status": "queued", "queue_position": q_pos}

    @api.get("/api/v1/jobs/{job_id}", dependencies=[Depends(_verify_api_key)])
    def get_job_status(job_id: str):
        with _JOBS_LOCK:
            job = _JOBS.get(job_id)
            if not job:
                raise HTTPException(status_code=404, detail="Trabajo no encontrado o caducado.")
            return {
                "job_id": job["job_id"],
                "action": job["action"],
                "status": job["status"],
                "queue_position": job["queue_position"],
                "result_type": job["result_type"],
                "result_json": job["result_json"] if job["status"] == "done" and job["result_type"] == "json" else None,
                "error": job["error"],
            }

    @api.get("/api/v1/jobs/{job_id}/download", dependencies=[Depends(_verify_api_key)])
    def download_job_file(job_id: str):
        with _JOBS_LOCK:
            job = _JOBS.get(job_id)
            if not job or job["status"] != "done" or not job["result_file"]:
                raise HTTPException(status_code=404, detail="Fichero de trabajo no disponible.")
            fpath = Path(job["result_file"])
        if not fpath.exists():
            raise HTTPException(status_code=404, detail="El fichero resultado ya fue purgado.")
        return FileResponse(path=str(fpath), filename=fpath.name, media_type="application/octet-stream")

    @api.post("/api/v1/pdf/{action}", dependencies=[Depends(_verify_api_key)])
    def pdf_tool_endpoint(
        action: str,
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        password: str = Form(""),
        watermark_text: str = Form(""),
        clean_scan: bool = Form(False),
        compression: str = Form("balanced"),
        grayscale: bool = Form(False),
        pdfa: bool = Form(False),
    ):
        if _is_pdf_tools_disabled():
            raise HTTPException(status_code=403, detail="Herramientas PDF deshabilitadas por política ENS.")
        from ..pdf_tools import optimize_pdf, remove_signatures, remove_watermarks, unlock_pdf

        in_path = _save_upload_to_temp(file)
        background_tasks.add_task(_cleanup_paths, in_path.parent)
        try:
            if action == "unlock":
                res = unlock_pdf(str(in_path), password=password)
            elif action == "remove-signatures":
                res = remove_signatures(str(in_path))
            elif action == "remove-watermarks":
                res = remove_watermarks(str(in_path), watermark_text=watermark_text, clean_scan_watermark=clean_scan)
            elif action == "optimize":
                res = optimize_pdf(str(in_path), compression=compression, grayscale=grayscale, pdfa=pdfa)
            else:
                raise HTTPException(status_code=400, detail=f"Acción PDF no válida: {action}")
            out_p = Path(res["output_path"])
            return FileResponse(path=str(out_p), filename=out_p.name, media_type="application/pdf")
        except HTTPException:
            raise
        except ValueError as ve:
            raise HTTPException(status_code=400, detail=str(ve))
        except Exception as e:
            logger.exception(f"[API] Error en herramienta PDF '{action}': {e}")
            raise HTTPException(status_code=500, detail="Error interno procesando el PDF.")

    return api


app = create_app()
