# Estrategia de Pruebas y Verificacion — Open OCReader

## 1. Identificacion del componente

- **Nombre:** Estrategia de Pruebas, Benchmarking de Arranque y Verificacion Funcional
- **Identificador:** `QA-STRATEGY-001`
- **Version:** `1.0`
- **Fecha de creacion:** `2026-12-02`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado (suite permanente `unittest` en `tests/` + baterias funcionales)
- **Ubicacion en el proyecto:** `docs/PRUEBAS/estrategia_pruebas.md`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

**¿Que problema queremos resolver?**
Garantizar que los cambios en arranque diferido, cargadores ofimaticos, RAG multi-documento, detector de IA e interfaz Qt 6 no introduzcan regresiones ni rompan el arranque rapido.

**Objetivo principal:**
Documentar los controles de verificacion ejecutados, los resultados reales observados y la hoja de ruta hacia una suite `unittest` persistente en `tests/`.

## 3. Analisis de alternativas y decisiones

Ante la ausencia inicial de una carpeta `tests/` en el repositorio, se combinaron verificaciones automatizadas ejecutables con `py_compile`, profiling de `sys.modules` y baterias temporales integrales en `QT_QPA_PLATFORM=offscreen`, dejando planificada la consolidacion en `tests/` ([`IDEA-001`](../IDEAS/PENDIENTES/IDEA-001-suite-unittest-permanente-ci.md)).

## 4. Funcionamiento interno

La verificacion actual cubre 5 niveles:
1. **Compilacion estatica:** `python -m py_compile` sobre todos los modulos editados.
2. **Benchmark de arranque e imports:** medicion de `import open_ocreader`, `OpenOCReaderQtWindow()` y asercion de que `sys.modules` no contiene modulos pesados (`rapidocr_onnxruntime`, `onnxruntime`, `tokenizers`, `cv2`, `huggingface_hub`, `requests`, `openpyxl`, `tkinter`, `reportlab`, `docx`).
3. **Seguridad y formatos ofimaticos:** validacion de `validate_input_file()`, rechazo de firmas falsificadas (`fake.xlsx`, `fake.csv`), extraccion con `DocumentLoader.extract_text_smart()` y conversion cruzada con `DocumentConverter.convert()`.
4. **Aislamiento RAG Chat Docs:** verificacion con mock de `LlamaRuntimeManager` de `selected_paths` y menciones explicitas `[DOC-1]`.
5. **Detector IA (Opcion D) y GUI Qt offscreen:** verificacion de texto mixto humano/IA, mock de `evaluate_prompt_logprobs`, PNG con chunk `parameters` de Stable Diffusion, exportacion `.html`/`.pdf`/`.docx`/`.json`, 4 pestanas, desplegable contextual y temas/idiomas.

## 5. Algoritmos y logica de decision

- Se emplea `QT_QPA_PLATFORM=offscreen` para instanciar `OpenOCReaderQtWindow` sin servidor grafico interactivo, ejecutando `app.processEvents()` tras cambiar pestanas o filtros.
- Los mocks de LLM (`MagicMock`) sustituyen llamadas HTTP a `llama-server` para verificar determinismo de prompts, filtrado `[DOC-N]` y fusion de puntuaciones sin depender de GPU en pruebas rapidas.

## 6. Eleccion tecnologica

- `py_compile`, `unittest.mock.MagicMock`, `tempfile`, `PySide6.QtWidgets.QApplication` (`offscreen`), `openpyxl`, `python-docx`, `reportlab`, `Pillow`.

## 7. Seguridad, rendimiento y mantenimiento

- **Seguridad:** Todas las pruebas operan en directorios temporales aislados (`tempfile.TemporaryDirectory`) que se eliminan automaticamente al terminar.
- **Rendimiento medido (2026-12-02):**
  - `import open_ocreader`: `0.006 s` (antes `13.972 s`).
  - Arranque completo `OpenOCReaderQtWindow()`: `0.943 s` – `1.048 s` con `[]` modulos pesados cargados.

## 8. Integracion y pruebas

**Resultados reales observados (2026-12-02):**
- `py_compile` sobre `ocr_tool.py`, `__init__.py`, `security.py`, `office_loader.py`, `document_loader.py`, `converter.py`, `i18n.py`, `gui_qt.py`, `ai/__init__.py`, `ai/hardware.py`, `ai/runtime_manager.py`, `ai/multi_doc_chat.py`, `ai/ai_detector.py`: **exit 0**.
- Bateria `verify_changes.py`: **`ALL_VERIFICATIONS_PASSED`** (10 formatos validados + 2 falsificaciones rechazadas + conversiones + aislamiento `MultiDocumentChat` + GUI Qt 4 pestanas + checkboxes + temas/i18n).
- Bateria `verify_ai_detector.py`: **`ALL_AI_DETECTOR_TESTS_PASSED`** (estilometria mixta `18.0 %` vs `59.9 %`, Opcion B mockeada `13.9 %` vs `84.0 %`, PNG Stable Diffusion `95.0 %` vs JPG `52.7 %`, exportaciones y visor Qt).

**Pendiente de verificar:**
- Ejecutar pruebas de integracion *end-to-end* con `llama-server` vivo y modelo GGUF real en `models/` y descargar/probar un clasificador ONNX real en `models/ai_detector_onnx/`.
- Consolidar una suite permanente en `tests/` ([`IDEA-001`](../IDEAS/PENDIENTES/IDEA-001-suite-unittest-permanente-ci.md)).

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 1.0 | 2026-12-02 | Documentacion inicial de estrategia y resultados | Trazabilidad QA | Linea base verificada |

## 10. Referencias y trazabilidad

- **ADRs:** [`ADR-003`](../DECISIONES/ADR-003-arranque-diferido-pep562-y-lanzador.md), [`ADR-004`](../DECISIONES/ADR-004-soporte-universal-ofimatica-y-hojas-calculo.md), [`ADR-005`](../DECISIONES/ADR-005-rag-hibrido-ast-sqlite-wal-y-selector-docs.md), [`ADR-006`](../DECISIONES/ADR-006-detector-ia-hibrido-opcion-d.md)
- **Ideas:** [`IDEA-001`](../IDEAS/PENDIENTES/IDEA-001-suite-unittest-permanente-ci.md)
