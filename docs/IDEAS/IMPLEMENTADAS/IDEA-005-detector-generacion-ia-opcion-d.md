# IDEA-005: Detector de Generacion por IA Hibrido (Opcion D)

## 1. Identificacion de la idea

- **Titulo:** Detector Local de Generacion por IA (Estilometria + Perplejidad + ONNX Opcional + Imagenes)
- **Identificador:** `IDEA-005`
- **Fecha de propuesta:** `2026-12-02`
- **Estado:** Implementada
- **Prioridad estimada:** Alta
- **Area del sistema afectada:** `ai/ai_detector.py`, `ai/runtime_manager.py`, `gui_qt.py`, `ocr_tool.py`

## 2. Origen y motivacion

**¿De donde surge la idea?**
Necesidad de estimar el porcentaje de contenido generado por IA en un fichero y senalar exactamente los bloques sospechosos sin salir del entorno local.
**¿Que necesidad o mejora aborda?**
Detectar trabajos con autoria mixta (ej. 20 % humano / 80 % IA) y verificar indicios en imagenes con 0 MB de descarga obligatoria.

## 3. Descripcion de la propuesta

Motor combinado en `ai_detector.py` (Nivel 1 Estilometria + Nivel 2 Perplejidad `llama-server` + Nivel 3 ONNX opcional + Imagenes C2PA/EXIF/ELA/Qwen3-VL) integrado en el desplegable de `Conversion y Herramientas`.

## 4. Beneficios esperados

- Privacidad total, explicabilidad bloque a bloque y exportacion a HTML/PDF/DOCX/JSON.

## 5. Riesgos, coste y dependencias

- 0 MB de serie; ~130-280 MB opcionales si se descarga el clasificador ONNX. Incluye descargo EU AI Act obligatorio.

## 6. Alternativas o enfoques posibles

Se evaluaron Opciones A, B, C y D; se eligio la Opcion D por combinar 0 MB base con escalabilidad ONNX.

## 7. Criterio de activacion o cierre

- **Cierre (Implementada 2026-12-02):** Verificada con `verify_ai_detector.py` (`ALL_AI_DETECTOR_TESTS_PASSED`).
- **Referencias vinculadas:** [`ADR-006`](../../DECISIONES/ADR-006-detector-ia-hibrido-opcion-d.md), [`detector_generacion_ia.md`](../../MODULOS/detector_generacion_ia.md)
