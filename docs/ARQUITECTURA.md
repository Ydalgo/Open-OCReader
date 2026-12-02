# Arquitectura Global — Open OCReader

- **Version documentada:** `0.3.2`
- **Licencia:** GNU GPL v3.0 (Copyleft fuerte)
- **Principio rector:** Procesamiento 100 % local (*offline / air-gapped*), separacion estricta entre OCR determinista y modelos generativos, y carga diferida para arranque instantaneo.

---

## 1. Diagrama de Capas

```mermaid
flowchart TD
    subgraph UI["Capa de Presentacion e Interfaces"]
        QT["GUI Qt 6 PySide6 (gui_qt.py)"]
        TK["GUI Respaldo Tkinter (gui.py)"]
        CLI["CLI (ocr_tool.py)"]
        API["REST API + PWA (server/api.py, web_ui.py)"]
    end

    subgraph ORCH["Capa de Orquestacion, Seguridad y Carga"]
        SEC["Seguridad y Magic Bytes (security.py)"]
        DLOAD["Cargador PDF/Imagen (document_loader.py)"]
        OLOAD["Cargador/Conversor Ofimatico (office_loader.py)"]
        CONV["Orquestador Conversion (converter.py)"]
        PDFT["Herramientas PDF (pdf_tools.py)"]
    end

    subgraph ENG["Motores de Procesamiento Local"]
        OCR["RapidOCR ONNX (engine.py)"]
        HW["Perfil Hardware (ai/hardware.py)"]
        RT["Gestor llama.cpp + Qwen3-VL + BGE-M3 (ai/runtime_manager.py)"]
        RAG["RAG AST + BM25 + RRF (ai/doc_tree.py, multi_doc_chat.py)"]
        AID["Detector IA Opcion D (ai/ai_detector.py)"]
        FMT["Constructores de Salida (formats/*.py)"]
    end

    subgraph PERS["Persistencia Local y Recursos"]
        DB[("SQLite WAL (cache/doc_ast_cache.db)")]
        LOGS["Logs Rotativos (logs/open_ocreader.log)"]
        CFG["Accesibilidad (config/accessibility.json)"]
        MODS["Modelos GGUF / ONNX (models/)"]
        BINS["Binarios llama.cpp (bin/)"]
    end

    QT --> SEC
    TK --> SEC
    CLI --> SEC
    API --> SEC

    QT --> CONV
    QT --> RAG
    QT --> AID
    QT --> PDFT
    CLI --> CONV
    CLI --> AID
    API --> CONV
    API --> PDFT

    CONV --> DLOAD
    CONV --> OLOAD
    CONV --> FMT
    DLOAD --> OLOAD
    DLOAD --> OCR

    RAG --> RT
    RAG --> DB
    AID --> RT
    AID --> DLOAD
    RT --> HW
    RT --> MODS
    RT --> BINS
    QT --> CFG
    API --> LOGS
```

---

## 2. Estructura Real del Codigo Fuente (`src/`)

| Ruta | Responsabilidad principal | Ficha relacionada |
| :--- | :--- | :--- |
| `src/Open_OCReader.pyw` | Lanzador Windows sin consola (`pythonw`) | [`interfaz_grafica_y_accesibilidad.md`](MODULOS/interfaz_grafica_y_accesibilidad.md) |
| `src/ocr_tool.py` | CLI principal y selector de motor GUI (`--gui-engine`) | [`interfaz_grafica_y_accesibilidad.md`](MODULOS/interfaz_grafica_y_accesibilidad.md) |
| `src/ocr_server.py` | Lanzador FastAPI/Uvicorn con TLS 1.3 y emparejamiento | [`servidor_api_y_web_ui.md`](MODULOS/servidor_api_y_web_ui.md) |
| `src/open_ocreader/__init__.py` | Exportacion diferida PEP 562 (`__getattr__`) y `launch_gui` | [`ADR-003`](DECISIONES/ADR-003-arranque-diferido-pep562-y-lanzador.md) |
| `src/open_ocreader/engine.py` | Envoltorio singleton de `RapidOCR` + `OCRBox` | [`nucleo_ocr_y_conversion.md`](MODULOS/nucleo_ocr_y_conversion.md) |
| `src/open_ocreader/document_loader.py` | Inspeccion rapida de PDF buscables, rasterizado y delegacion ofimatica | [`nucleo_ocr_y_conversion.md`](MODULOS/nucleo_ocr_y_conversion.md) |
| `src/open_ocreader/office_loader.py` | Lectura y exportacion nativa de hojas de calculo y ofimatica | [`cargador_ofimatico.md`](MODULOS/cargador_ofimatico.md) |
| `src/open_ocreader/converter.py` | Orquestador de conversion y traduccion fiel a 10 formatos | [`nucleo_ocr_y_conversion.md`](MODULOS/nucleo_ocr_y_conversion.md) |
| `src/open_ocreader/pdf_tools.py` | Desbloqueo, eliminacion de firmas `/Sig`, marcas de agua y compresion | [`nucleo_ocr_y_conversion.md`](MODULOS/nucleo_ocr_y_conversion.md) |
| `src/open_ocreader/formats/*.py` | Constructores (`pdf`, `docx`, `odt`, `excel`, `ods`, `csv`, `epub`, `txt`, `json`, `conversation_exporter`) | [`nucleo_ocr_y_conversion.md`](MODULOS/nucleo_ocr_y_conversion.md) |
| `src/open_ocreader/ai/__init__.py` | Carga diferida PEP 562 de componentes IA | [`ADR-003`](DECISIONES/ADR-003-arranque-diferido-pep562-y-lanzador.md) |
| `src/open_ocreader/ai/hardware.py` | Deteccion CPU/RAM/Vulkan/Metal/CUDA y perfiles IA | [`motor_ia_y_runtime.md`](MODULOS/motor_ia_y_runtime.md) |
| `src/open_ocreader/ai/runtime_manager.py` | Ciclo de vida de `llama-server`, SHA-256, `chat_completion`, `embed_texts`, `evaluate_prompt_logprobs` | [`motor_ia_y_runtime.md`](MODULOS/motor_ia_y_runtime.md) |
| `src/open_ocreader/ai/doc_tree.py` | Arbol AST documental, BM25Okapi, BPE y RRF hibrido | [`rag_ast_cache_y_chat.md`](MODULOS/rag_ast_cache_y_chat.md) |
| `src/open_ocreader/ai/doc_cache.py` | Cache SQLite WAL comprimida (`zstd`/`zlib`) y proyectos por SHA-256 | [`rag_ast_cache_y_chat.md`](MODULOS/rag_ast_cache_y_chat.md) |
| `src/open_ocreader/ai/multi_doc_chat.py` | Chat multi-documento con filtro `selected_paths` y `[DOC-N]` | [`rag_ast_cache_y_chat.md`](MODULOS/rag_ast_cache_y_chat.md) |
| `src/open_ocreader/ai/ai_detector.py` | Detector de generacion por IA (Estilometria + Perplejidad + ONNX + Imagenes) | [`detector_generacion_ia.md`](MODULOS/detector_generacion_ia.md) |
| `src/open_ocreader/ai/document_qa.py` | Preguntas con citas, resumen Map-Reduce y Lectura Facil UNE 153101 EX | [`motor_ia_y_runtime.md`](MODULOS/motor_ia_y_runtime.md) |
| `src/open_ocreader/ai/translator.py` | Traduccion contextual por bloques o cajas visuales | [`motor_ia_y_runtime.md`](MODULOS/motor_ia_y_runtime.md) |
| `src/open_ocreader/ai/anonymizer.py` | Anonimizador RGPD hibrido (12 patrones Regex + LLM opcional) | [`motor_ia_y_runtime.md`](MODULOS/motor_ia_y_runtime.md) |
| `src/open_ocreader/ai/handwriting_ocr.py` | Transcripcion de manuscritos via vision `Qwen3-VL` | [`motor_ia_y_runtime.md`](MODULOS/motor_ia_y_runtime.md) |
| `src/open_ocreader/ai/guardrails.py` | Prompt Madre institucional con rieles de cortesia, neutralidad e idioma | [`motor_ia_y_runtime.md`](MODULOS/motor_ia_y_runtime.md) |
| `src/open_ocreader/ai/chunking.py` | Division de texto largo por parrafos y solapamiento | [`motor_ia_y_runtime.md`](MODULOS/motor_ia_y_runtime.md) |
| `src/open_ocreader/gui_qt.py` | Interfaz principal Qt 6 (4 pestanas, pestana unificada y Chat Docs redisenado) | [`interfaz_grafica_y_accesibilidad.md`](MODULOS/interfaz_grafica_y_accesibilidad.md) |
| `src/open_ocreader/gui.py` | Interfaz de respaldo en Tkinter | [`interfaz_grafica_y_accesibilidad.md`](MODULOS/interfaz_grafica_y_accesibilidad.md) |
| `src/open_ocreader/gui_common.py` | Utilidades compartidas GUI, instancia unica y textos legales | [`interfaz_grafica_y_accesibilidad.md`](MODULOS/interfaz_grafica_y_accesibilidad.md) |
| `src/open_ocreader/accessibility.py` | Temas WCAG AAA, dislexia, zoom global y TTS offline | [`interfaz_grafica_y_accesibilidad.md`](MODULOS/interfaz_grafica_y_accesibilidad.md) |
| `src/open_ocreader/i18n.py` | Internacionalizacion en 7 idiomas (`es`, `en`, `sv`, `fr`, `de`, `pt`, `it`) | [`interfaz_grafica_y_accesibilidad.md`](MODULOS/interfaz_grafica_y_accesibilidad.md) |
| `src/open_ocreader/security.py` | Magic Bytes, SHA-256, anti Zip-Slip, anti CSV injection, anti prompt injection | [`seguridad_gobernanza_y_mantenimiento.md`](MODULOS/seguridad_gobernanza_y_mantenimiento.md) |
| `src/open_ocreader/governance.py` | Generador de informes de gobernanza IA y ENS (`.docx`, `.md`, `.json`) | [`seguridad_gobernanza_y_mantenimiento.md`](MODULOS/seguridad_gobernanza_y_mantenimiento.md) |
| `src/open_ocreader/logger.py` | Logging rotativo y formato SIEM/Syslog JSON | [`seguridad_gobernanza_y_mantenimiento.md`](MODULOS/seguridad_gobernanza_y_mantenimiento.md) |
| `src/open_ocreader/paths.py` | Resolucion de rutas portables, instaladas (MSI/ProgramData) y usuario | [`seguridad_gobernanza_y_mantenimiento.md`](MODULOS/seguridad_gobernanza_y_mantenimiento.md) |
| `src/open_ocreader/maintenance.py` | Limpieza de cache, logs y reinstalacion robusta | [`seguridad_gobernanza_y_mantenimiento.md`](MODULOS/seguridad_gobernanza_y_mantenimiento.md) |
| `src/open_ocreader/updater.py` | Comprobador y aplicador seguro de actualizaciones desde GitHub | [`seguridad_gobernanza_y_mantenimiento.md`](MODULOS/seguridad_gobernanza_y_mantenimiento.md) |
| `src/open_ocreader/server/api.py` | Servidor FastAPI REST, autenticacion, trabajos asincronos y Rate Limit | [`servidor_api_y_web_ui.md`](MODULOS/servidor_api_y_web_ui.md) |
| `src/open_ocreader/server/web_ui.py` | Aplicacion web PWA responsiva 100 % offline | [`servidor_api_y_web_ui.md`](MODULOS/servidor_api_y_web_ui.md) |

---

## 3. Flujos Principales del Sistema

1. **Arranque diferido de la GUI (`Iniciar.bat` -> `gui_qt.py`):**
   - `ensure_python.bat` resuelve el interprete en ruta rapida sin invocar PowerShell cuando ya existe Python local.
   - `Iniciar.bat` verifica paquetes con `importlib.util.find_spec(...)` sin importar librerias pesadas.
   - `OpenOCReaderQtWindow` carga unicamente `PySide6`, configuracion de accesibilidad y perfil de hardware cacheado (`~0,94 s` en frio offscreen).
2. **Conversion y Herramientas unificadas:**
   - Al cargar ficheros, `classify_file_category()` determina la categoria (`pdf`, `image`, `spreadsheet`, `office_doc`, `text`) y puebla `tool_action_combo` solo con las acciones compatibles.
   - Las hojas de calculo y documentos ofimaticos se procesan directamente en `office_loader.py` sin rasterizacion ni OCR.
3. **Chat Multi-Documento con Alcance Estricto (`Chat Docs`):**
   - Al entrar en `Chat Docs` se oculta el panel superior de carga; el usuario arrastra ficheros directamente sobre `_ChatDocsListWidget`.
   - Cada documento indexado en `cache/doc_ast_cache.db` (AST + BGE-M3 opcional) tiene casilla de seleccion (`selected_paths`) y codigo `DOC-N`.
   - `MultiDocumentChat.ask()` filtra exclusivamente por los documentos marcados y, si la pregunta menciona `[DOC-N]`, restringe el contexto a ese documento concreto.
4. **Detector de Generacion por IA (Opcion D):**
   - Combina estilometria Python (0 MB) + perplejidad real por token en `llama-server` (`evaluate_prompt_logprobs`) + clasificador ONNX opcional + analisis de imagenes (C2PA/EXIF/PNG + ELA/Laplaciano + Qwen3-VL).

---

## 4. Trazabilidad Documental

- Decisiones arquitectonicas: [`DECISIONES/README.md`](DECISIONES/README.md)
- Fichas de modulos: [`MODULOS/README.md`](MODULOS/README.md)
- Algoritmos y formulas: [`ALGORITMOS/README.md`](ALGORITMOS/README.md)
- Estrategia y resultados de pruebas: [`PRUEBAS/estrategia_pruebas.md`](PRUEBAS/estrategia_pruebas.md)
- Ideas y evolucion futura: [`IDEAS/README.md`](IDEAS/README.md)
- Historial de versiones: [`HISTORIAL/CHANGELOG.md`](HISTORIAL/CHANGELOG.md)
