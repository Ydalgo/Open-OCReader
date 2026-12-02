# Historial de Cambios (`docs/HISTORIAL/CHANGELOG.md`) — Open OCReader

> Registro oficial de evolucion tecnica del proyecto. Ver tambien [`CHANGELOG.md`](../../CHANGELOG.md) en la raiz.

---

## [0.3.2] - 2026-12-02

### Anadido
- **Detector de Generacion por IA Hibrido — Opcion D (`src/open_ocreader/ai/ai_detector.py`):**
  - Nivel 1 (0 MB): estilometria y forense Python por bloques (*burstiness*, MATTR, trigramas, marcadores LLM ES/EN, Unicode invisible, metadatos PDF/DOCX y contraste de autoria mixta).
  - Nivel 2 (0 MB extra): perplejidad real por token (`evaluate_prompt_logprobs()` en `runtime_manager.py`) mediante `llama-server` con respaldo por lotes `Qwen3-VL`.
  - Nivel 3 (opcional bajo demanda): `OnnxAITextClassifier` en CPU (`onnxruntime` + `tokenizers`) en `models/ai_detector_onnx/`.
  - Comprobacion basica de imagenes (metadatos C2PA/EXIF/PNG + ELA/Laplaciano OpenCV + revision visual `Qwen3-VL`).
  - Integrado en `Conversión y Herramientas` (`ai_detect`) con visor HTML coloreado (🔴/🟡/🟢), filtros, exportacion (`.html`, `.pdf`, `.docx`, `.json`), descargo EU AI Act y CLI `--ai detect_ai`.
- **Soporte Universal de Hojas de Calculo y Ficheros Ofimaticos (`src/open_ocreader/office_loader.py`):**
  - Admite `.xlsx`, `.xlsm`, `.xls`, `.ods`, `.csv`, `.tsv`, `.docx`, `.odt`, `.pptx`, `.odp`, `.rtf`, `.epub`, `.doc`, `.ppt`, `.txt`, `.md`, `.markdown`, `.html`, `.htm`, `.xml`, `.json`.
  - Validacion de firmas magicas ampliada en `security.py` e integracion en `document_loader.py` y `converter.py` (conversion y traduccion directa sin OCR).
- **Migracion al Estandar de Proyectos (`ADR-008`):**
  - Reorganizacion completa del repositorio segun `estandar-proyectos`: `herramientas/` (antes `scripts/` y `deploy/`), `recursos/` (antes `ico/` y `samples/`), `binarios/` (antes `bin/`), `datos/{modelos,cache,logs,config,offline_repo}/`, `compilaciones/` y suite permanente `tests/` (`unittest`, 7/7 pruebas pasando).
  - Actualizacion de `.gitignore`, `.dockerignore`, `paths.py`, `logger.py`, `doc_cache.py`, `runtime_manager.py`, `gui_common.py`, lanzadores `.bat`/`.sh`, `.spec`, `Dockerfile`, `docker-compose.yml` y `.github/workflows/release.yml`.
- **Documentacion Retroactiva Completa (`docs/`):**
  - Adaptacion de `AGENTS.md` y `docs/PLANTILLAS/` a `Open OCReader`, creacion de `docs/README.md`, `docs/ARQUITECTURA.md`, 7 ADRs (`ADR-001` a `ADR-007`), 8 fichas en `docs/MODULOS/`, 4 fichas en `docs/ALGORITMOS/`, `docs/PRUEBAS/estrategia_pruebas.md` y `docs/IDEAS/`.

### Mejorado
- **Arranque Ultrarrapido (~0,94 s vs ~14-30 s):**
  - Carga diferida PEP 562 en `open_ocreader/__init__.py` y `open_ocreader/ai/__init__.py`, imports diferidos en `runtime_manager.py`, `ocr_tool.py` y `gui_qt.py`, `@functools.lru_cache` en `get_hardware_profile()`, `find_spec` en `Iniciar.bat`, via rapida en `ensure_python.bat` y `upx=False` en `Open_OCReader.spec`.
- **Pestana Unificada «Conversion y Herramientas» (`gui_qt.py`):**
  - Unifica `Conversion`, `Herramientas PDF` e `IA y Vision` en 4 pestanas totales con desplegable dinamico adaptado al tipo de fichero cargado.
- **Redisenio de «Chat Docs» y Aislamiento Estricto (`multi_doc_chat.py`, `gui_qt.py`):**
  - Oculta `input_group` en `Chat Docs` e integra drag & drop en `_ChatDocsListWidget`, casillas de seleccion por documento (`selected_paths`), deteccion explicita de `[DOC-N]` en `ask()`, burbujas Markdown/tablas HTML y compositor multilinea (`Enter` / `Shift+Enter`).

---

## [0.3.1] - 2026-11-20

- Migracion a Qt 6 (`PySide6`) con modo dual `--gui-engine auto|qt|tk`, accesibilidad WCAG AAA, Lectura Facil (UNE 153101 EX), TTS offline, `guardrails.py`, `conversation_exporter.py`, traduccion directa fiel a 10 formatos, PWA `web_ui.py`, Docker y endurecimiento ENS/RGPD (`sanitize_llm_input`, Magic Bytes WebP, SHA-256 obligatorio en `llama.cpp`).

## [0.3.0] - 2026-11-19

- Deteccion inteligente de PDFs buscables (0 OCR redundante), PDF/A-2b, `pdf_tools.py`, perfiles dinamicos de hardware, RAG AST + BM25 + BGE-M3 + SQLite WAL (`doc_ast_cache.db`), anonimizador 2 pasos y kit MSI empresarial.

## [0.2.0] - 2026-11-19

- Fase 2 IA local (`llama.cpp` + `Qwen3-VL`), servidor REST `FastAPI`, TLS 1.3, `security.py`, `governance.py` y licencia GNU GPL v3.0.

## [0.1.0] - 2026-11-19

- Fase 1 OCR estructural offline (`RapidOCR` ONNX) a PDF Sandwich, DOCX, XLSX, TXT y JSON.
