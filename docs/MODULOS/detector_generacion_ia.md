# Modulo: Detector de Generacion por IA (`ai_detector.py`)

## 1. Identificacion del componente

- **Nombre:** Detector Multisenal de Contenido Generado por IA (Documentos e Imagenes)
- **Identificador:** `MOD-AI-DETECTOR`
- **Version:** `1.0`
- **Fecha de creacion:** `2026-12-02`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/ai/ai_detector.py`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

Estimar que porcentaje de un documento o imagen presenta indicios de haber sido generado por IA, senalando bloque por bloque que partes son sospechosas (ej. trabajo mixto 20 % humano / 80 % IA) y por que, 100 % offline.

## 3. Analisis de alternativas y decisiones

Se adopto la Opcion D (Hibrido Estilometria + Perplejidad `llama-server` de serie con 0 MB extra + clasificador ONNX opcional bajo demanda + comprobacion basica de imagenes). Ver [`ADR-006`](../DECISIONES/ADR-006-detector-ia-hibrido-opcion-d.md).

## 4. Funcionamiento interno

- `AIDetector.analyze_file(file_path, use_llm, use_onnx, progress_cb)` despacha a `analyze_image()` si es imagen o extrae texto via `DocumentLoader` y llama a `analyze_text()`.
- `OnnxAITextClassifier`: gestiona `models/ai_detector_onnx/`, descarga opcional `download_model()` desde Hugging Face (`DEFAULT_ONNX_REPO = "mujian2026/multilingual-ai-text-detector"`), e inferencia CPU en `onnxruntime` + `tokenizers`.
- `render_report_html(report, palette, filter_mode)` y `export_ai_detection_report(report, output_path, output_format)` (`html`, `pdf`, `docx`, `json`).

## 5. Algoritmos y logica de decision

Ver ficha completa [`deteccion_ia_multisenal.md`](../ALGORITMOS/deteccion_ia_multisenal.md).

## 6. Eleccion tecnologica

- `onnxruntime`, `tokenizers`, `llama-server` (`evaluate_prompt_logprobs`), `opencv-python`, `numpy`, `Pillow`, `reportlab`, `python-docx`.

## 7. Seguridad, rendimiento y mantenimiento

- **Etica:** `AI_DETECTOR_DISCLAIMER` obligatorio en pantalla y en exportaciones.
- **Rendimiento:** Evaluacion LLM acotada a los 40 bloques mas largos en documentos extensos; `is_installed()` no importa `onnxruntime`.

## 8. Integracion y pruebas

- Integrado en `gui_qt.py` (`ai_detect`) y `ocr_tool.py` (`--ai detect_ai`). Validado en `verify_ai_detector.py` con texto mixto, mock de logprobs, imagen PNG con chunk `parameters` y exportacion a 4 formatos.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 1.0 | 2026-12-02 | Creacion inicial de `ai_detector.py` | Nueva utilidad solicitada | Deteccion local Opcion D |

## 10. Referencias y trazabilidad

- **ADRs:** [`ADR-006`](../DECISIONES/ADR-006-detector-ia-hibrido-opcion-d.md)
- **Algoritmos:** [`deteccion_ia_multisenal.md`](../ALGORITMOS/deteccion_ia_multisenal.md)
