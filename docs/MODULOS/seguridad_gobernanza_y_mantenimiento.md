# Modulo: Seguridad, Gobernanza, Rutas, Logs y Mantenimiento

## 1. Identificacion del componente

- **Nombre:** Capa Transversal de Seguridad, Gobernanza, Rutas, Logging y Actualizacion
- **Identificador:** `MOD-SEC-GOV`
- **Version:** `0.3.2`
- **Fecha de creacion:** `2026-11-19`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/security.py`, `src/open_ocreader/governance.py`, `src/open_ocreader/logger.py`, `src/open_ocreader/paths.py`, `src/open_ocreader/maintenance.py`, `src/open_ocreader/updater.py`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

Garantizar cumplimiento ENS/RGPD/EU AI Act, rutas escribibles tanto en ejecucion portable como instalada (MSI en `Program Files` + `ProgramData` + `%LOCALAPPDATA%`), auditoria SIEM y mantenimiento sin errores de permisos.

## 3. Analisis de alternativas y decisiones

Centralizar todas las primitivas de seguridad y rutas en modulos transversales sin dependencias GUI. Ver [`ADR-007`](../DECISIONES/ADR-007-seguridad-ens-y-servidor-api-rest.md).

## 4. Funcionamiento interno

- **`security.py`:** `ALLOWED_INPUT_EXTENSIONS` (agrupando `PDF_EXTENSIONS`, `IMAGE_EXTENSIONS`, `SPREADSHEET_EXTENSIONS`, `OFFICE_DOC_EXTENSIONS`, `TEXT_EXTENSIONS`), `validate_input_file()`, `verify_sha256()`, `safe_extract_zip()`, `safe_extract_tar()`, `sanitize_spreadsheet_text()`, `sanitize_llm_input()`, `private_temp_dir()`, `write_private_secret_file()`.
- **`paths.py`:** `get_app_base_dir()`, `get_user_data_dir()` (`%LOCALAPPDATA%/Open OCReader` si la raiz es solo lectura), `resolve_asset_dir()` (busca primero en app/portable y luego en `ProgramData/Open OCReader`).
- **`logger.py`:** `get_logger()` con rotacion y soporte JSON SIEM / `OPEN_OCREADER_LOCK_LOGS=1`.
- **`governance.py`:** `generate_governance_report()` exportando inventario de cumplimiento a `.docx`, `.md` o `.json`.
- **`maintenance.py`:** `clear_cache()`, `clear_logs()`, `clean_and_reinstall()` (termina procesos `llama-server.exe` bloqueantes).
- **`updater.py`:** `check_for_updates()`, `apply_update()` con tope 50 MB y bloqueo de binarios ejecutables.

## 5. Algoritmos y logica de decision

- Validacion por firma magica en `security.py` (`_check_magic_for_extension` sobre los primeros 512 bytes del fichero).

## 6. Eleccion tecnologica

- Python stdlib (`hashlib`, `hmac`, `secrets`, `logging.handlers`, `zipfile`, `tarfile`, `pathlib`).

## 7. Seguridad, rendimiento y mantenimiento

- `MAX_INPUT_FILE_BYTES = 100 MB`, `MAX_PDF_PAGES = 300`, `MAX_IMAGE_PIXELS = 80_000_000`, `MAX_ARCHIVE_TOTAL_BYTES = 2 GB`, `MAX_ARCHIVE_MEMBERS = 5000`.

## 8. Integracion y pruebas

- Validado `validate_input_file()` sobre los 10 formatos representativos y rechazo de falsificaciones (`fake.xlsx`, `fake.csv`).

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 0.3.1 | 2026-11-20 | `sanitize_llm_input`, blindaje `updater.py`, `paths.py` MSI | Auditoria ENS | Seguridad reforzada |
| 0.3.2 | 2026-12-02 | Extensiones ofimaticas y hojas de calculo en `security.py` | Soporte universal | Validacion completa |

## 10. Referencias y trazabilidad

- **ADRs:** [`ADR-004`](../DECISIONES/ADR-004-soporte-universal-ofimatica-y-hojas-calculo.md), [`ADR-007`](../DECISIONES/ADR-007-seguridad-ens-y-servidor-api-rest.md)
