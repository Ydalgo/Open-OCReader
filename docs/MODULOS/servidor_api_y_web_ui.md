# Modulo: Servidor API REST y Web UI PWA

## 1. Identificacion del componente

- **Nombre:** Servidor FastAPI REST y Aplicacion Web Responsiva Offline
- **Identificador:** `MOD-SERVER-API`
- **Version:** `0.3.1`
- **Fecha de creacion:** `2026-11-19`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/ocr_server.py`, `src/open_ocreader/server/api.py`, `src/open_ocreader/server/web_ui.py`, `Dockerfile`, `docker-compose.yml`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

Permitir el despliegue centralizado en servidor Linux/Windows o Docker para multiples clientes (PC y movil en intranet) mediante API REST autenticada e interfaz web PWA 100 % offline.

## 3. Analisis de alternativas y decisiones

Se eligio `FastAPI` + `Uvicorn` frente a Flask por tipado Pydantic, OpenAPI (`/docs`), streaming/tareas en segundo plano y rendimiento async. Ver [`ADR-007`](../DECISIONES/ADR-007-seguridad-ens-y-servidor-api-rest.md).

## 4. Funcionamiento interno

Endpoints verificados en `src/open_ocreader/server/api.py`:
- **Web UI y PWA:** `GET /`, `GET /app`, `GET /manifest.webmanifest`, `GET /sw.js`, `GET /icon.png`, `GET /pair`.
- **Autenticacion y Salud:** `POST /api/v1/auth/session`, `POST /api/v1/auth/logout`, `POST /api/v1/auth/pair-code`, `GET /api/v1/health`, `GET /api/v1/governance`.
- **Conversion y Trabajos:** `POST /api/v1/convert`, `POST /api/v1/jobs`, `GET /api/v1/jobs/{job_id}`, `GET /api/v1/jobs/{job_id}/download`.
- **IA Local:** `POST /api/v1/ai/transcribe`, `POST /api/v1/ai/summarize`, `POST /api/v1/ai/easy-read`, `POST /api/v1/ai/translate`, `POST /api/v1/ai/translate-document`, `POST /api/v1/ai/anonymize`, `POST /api/v1/ai/ask`.
- **Herramientas PDF:** `POST /api/v1/pdf/{action}` (`unlock`, `remove-signatures`, `remove-watermarks`, `optimize`), desactivables con `OPEN_OCREADER_DISABLE_PDF_TOOLS=1`.

## 5. Algoritmos y logica de decision

- Rate limiting por IP con ventana deslizante y purga periodica de buckets inactivos; soporte `X-Real-IP` tras proxy confiable (`127.0.0.1` o `OPEN_OCREADER_TRUST_PROXY=1`).

## 6. Eleccion tecnologica

- `fastapi`, `uvicorn`, `python-multipart`, `Dockerfile` (usuario no-root `ocreader`), Nginx TLS 1.3 (`deploy/nginx_tls13.conf`).

## 7. Seguridad, rendimiento y mantenimiento

- Uploads limitados en streaming por `MAX_INPUT_FILE_BYTES = 100 MB` a `private_temp_dir()`, validacion `validate_input_file()` y limpieza garantizada en `finally`.
- Ver [`GUIA_DESPLIEGUE_SERVIDOR.md`](../GUIA_DESPLIEGUE_SERVIDOR.md).

## 8. Integracion y pruebas

- Reutiliza `DocumentConverter`, `DocumentLoader`, `pdf_tools`, `DocumentQA`, `DocumentTranslator`, `DocumentAnonymizer` y `generate_governance_report()`.
- Pendiente: exponer `/api/v1/ai/detect` en la API REST (ver [`IDEA-003`](../IDEAS/PLANIFICADAS/IDEA-003-endpoint-api-detector-ia-y-web-ui.md)).

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 0.2.0 | 2026-11-19 | API REST inicial + TLS 1.3 + Nginx | Uso multiusuario | Servicio intranet |
| 0.3.1 | 2026-11-20 | PWA `web_ui.py`, pairing, `easy-read`, hardening | Acceso movil offline | Seguridad y UX |

## 10. Referencias y trazabilidad

- **ADRs:** [`ADR-007`](../DECISIONES/ADR-007-seguridad-ens-y-servidor-api-rest.md)
- **Ideas:** [`IDEA-003`](../IDEAS/PLANIFICADAS/IDEA-003-endpoint-api-detector-ia-y-web-ui.md)
