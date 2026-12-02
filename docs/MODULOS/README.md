# Modulos del Sistema — Open OCReader

> Cada ficha tecnica sigue [`FICHA_TECNICA.md`](../PLANTILLAS/FICHA_TECNICA.md) (10 secciones completas) y documenta exclusivamente rutas y simbolos reales de `src/open_ocreader/`.

| Modulo / Area | Archivos fuente cubiertos | Ficha tecnica |
| :--- | :--- | :--- |
| **Nucleo OCR y Conversion** | `engine.py`, `document_loader.py`, `converter.py`, `pdf_tools.py`, `formats/*.py` | [`nucleo_ocr_y_conversion.md`](nucleo_ocr_y_conversion.md) |
| **Cargador Ofimatico** | `office_loader.py` | [`cargador_ofimatico.md`](cargador_ofimatico.md) |
| **Motor IA y Runtime** | `ai/hardware.py`, `ai/runtime_manager.py`, `ai/guardrails.py`, `ai/chunking.py`, `ai/handwriting_ocr.py`, `ai/translator.py`, `ai/anonymizer.py`, `ai/document_qa.py` | [`motor_ia_y_runtime.md`](motor_ia_y_runtime.md) |
| **RAG AST, Cache y Chat** | `ai/doc_tree.py`, `ai/doc_cache.py`, `ai/multi_doc_chat.py` | [`rag_ast_cache_y_chat.md`](rag_ast_cache_y_chat.md) |
| **Detector Generacion IA** | `ai/ai_detector.py` | [`detector_generacion_ia.md`](detector_generacion_ia.md) |
| **Interfaz Grafica y Accesibilidad** | `gui_qt.py`, `gui.py`, `gui_common.py`, `accessibility.py`, `i18n.py`, `ocr_tool.py`, `Open_OCReader.pyw` | [`interfaz_grafica_y_accesibilidad.md`](interfaz_grafica_y_accesibilidad.md) |
| **Servidor API y Web UI** | `ocr_server.py`, `server/api.py`, `server/web_ui.py` | [`servidor_api_y_web_ui.md`](servidor_api_y_web_ui.md) |
| **Seguridad, Gobernanza y Mantenimiento** | `security.py`, `governance.py`, `logger.py`, `paths.py`, `maintenance.py`, `updater.py` | [`seguridad_gobernanza_y_mantenimiento.md`](seguridad_gobernanza_y_mantenimiento.md) |

---

[Volver al indice principal](../README.md) | [Ver Arquitectura](../ARQUITECTURA.md)
