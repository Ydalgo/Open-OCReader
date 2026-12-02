# ADR-007: Controles de Seguridad ENS/RGPD y Endurecimiento del Servidor API REST

> **Regla Fundamental:** Documenta las medidas de ciberseguridad aplicables a entradas de ficheros, descargas de modelos, prompts LLM y servidor FastAPI/Docker.

## 1. Identificacion del componente

- **Nombre:** Marco de Seguridad Centralizado y Servidor API Endurecido
- **Identificador:** `ADR-007`
- **Version:** `1.1`
- **Fecha de creacion:** `2026-11-20`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/security.py`, `src/open_ocreader/server/api.py`, `src/open_ocreader/updater.py`, `src/open_ocreader/governance.py`, `Dockerfile`, `docker-compose.yml`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

**¿Que problema queremos resolver?**
Al procesar documentos externos no confiables, descargar modelos/binarios de Internet y exponer una API REST en intranet, existen riesgos de: bombas de descompresion, Zip-Slip/Tar-Slip, CSV/Formula injection, inyeccion indirecta de prompts al LLM, manipulacion de binarios y abuso de endpoints HTTP.

**¿Por que es necesario?**
Cumplimiento con Esquema Nacional de Seguridad (ENS), RGPD/LOPDGDD y EU AI Act.

**Objetivo principal:**
Centralizar todas las validaciones criptograficas y defensivas en `security.py` y endurecer `server/api.py`, `updater.py` y el contenedor Docker.

## 3. Analisis de alternativas y decisiones

**Soluciones consideradas:**
1. **Validaciones ad-hoc dispersas por cada modulo:** Propenso a omisiones.
2. **Modulo unico `security.py` + middleware REST + politica no-root:** Unico punto de verdad auditable.

**Solucion elegida:**
Alternativa 2 (`security.py` obligatorio en todo punto de entrada).

## 4. Funcionamiento interno

- `validate_input_file()`: comprueba existencia de fichero regular, extension en `ALLOWED_INPUT_EXTENSIONS`, tamano `<= 100 MB` y firma magica en los primeros 512 bytes.
- `verify_sha256()`: verifica hash criptografico con `hmac.compare_digest` y elimina el fichero si falla.
- `safe_extract_zip()` / `safe_extract_tar()`: bloquean symlinks, rutas fuera de destino (`is_within_directory`), `MAX_ARCHIVE_MEMBERS = 5000` y `MAX_ARCHIVE_TOTAL_BYTES = 2 GB`.
- `sanitize_spreadsheet_text()`: antepone `'` a celdas que empiezan por `=`, `+`, `-`, `@`, `\t`, `\r`, `\n`.
- `sanitize_llm_input()`: neutraliza delimitadores de control (`<|im_start|>`, `<|system|>`, `=== DOCUMENT`, `[SYSTEM]`, etc.).
- `server/api.py`: autenticacion `X-API-Key` / cookie HttpOnly de sesion / pairing temporal, Rate Limiting por IP con purga periodica, CORS configurable, TLS 1.3 opcional, politica `OPEN_OCREADER_DISABLE_PDF_TOOLS=1` y usuario no-root `ocreader` en `Dockerfile`.

## 5. Algoritmos y logica de decision

**Nombre del algoritmo:** Validacion multicapa de entradas y neutralizacion de tokens
**Principio de funcionamiento:** Defensa en profundidad: todo upload HTTP se escribe en streaming en `private_temp_dir()` cortando al superar `MAX_INPUT_FILE_BYTES`, se valida por firma binaria antes de abrir con librerias nativas y se limpia en bloque `finally`.
**Limitaciones conocidas:** Los ficheros de texto plano (`.txt`, `.csv`, `.md`) carecen de cabecera binaria fija; se verifica ausencia de bytes nulos (`b"\x00"` salvo BOM UTF-16).

## 6. Eleccion tecnologica

- `hashlib`, `hmac`, `secrets`, `tempfile` (stdlib Python) + `fastapi`, `uvicorn`.

## 7. Seguridad, rendimiento y mantenimiento

- **Seguridad:** Bloqueo de ejecutables en `updater.py` (`.exe`, `.dll`, `.so`, `.bin`), tope 50 MB en streaming, `OPEN_OCREADER_LOCK_LOGS=1` para inmutabilidad de logs SIEM JSON.
- **Rendimiento:** Lectura de solo 512 bytes para validacion de cabecera y streaming por bloques de 256 KB en uploads API.

## 8. Integracion y pruebas

- Validado en `security.py` contra extensiones validas y falsificaciones (`fake.xlsx`, `fake.csv`).

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 1.0 | 2026-11-20 | Endurecimiento completo ENS, Indirect Prompt Injection, SHA-256 | Auditoria de seguridad | Cumplimiento ENS/RGPD |
| 1.1 | 2026-12-02 | Ampliacion Magic Bytes para 21 formatos ofimaticos y texto | Soporte ofimatico | Validacion uniforme |

## 10. Referencias y trazabilidad

- **Modulos relacionados:** [`seguridad_gobernanza_y_mantenimiento.md`](../MODULOS/seguridad_gobernanza_y_mantenimiento.md), [`servidor_api_y_web_ui.md`](../MODULOS/servidor_api_y_web_ui.md)
- **Cumplimiento:** [`CUMPLIMIENTO_IA_Y_LICENCIA.md`](../CUMPLIMIENTO_IA_Y_LICENCIA.md)
