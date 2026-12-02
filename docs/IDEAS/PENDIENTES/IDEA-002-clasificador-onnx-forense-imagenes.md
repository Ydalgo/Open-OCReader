# IDEA-002: Clasificador ONNX Forense Dedicado para Imagenes IA

## 1. Identificacion de la idea

- **Titulo:** Clasificador ONNX Forense Dedicado para Imagenes Generadas por IA
- **Identificador:** `IDEA-002`
- **Fecha de propuesta:** `2026-12-02`
- **Estado:** Pendiente
- **Prioridad estimada:** Media
- **Area del sistema afectada:** `src/open_ocreader/ai/ai_detector.py`, `gui_qt.py`

## 2. Origen y motivacion

**¿De donde surge la idea?**
Analisis de coste en almacenamiento al disenar la Opcion D del detector de IA.
**¿Que necesidad o mejora aborda?**
Mejorar la deteccion de imagenes generadas por Midjourney/Flux/SDXL cuando los metadatos EXIF/C2PA han sido eliminados.

## 3. Descripcion de la propuesta

Anadir un modelo visual cuantizado INT8 en ONNX (~80-150 MB) descargable bajo demanda en `models/ai_detector_image_onnx/` ejecutado con `onnxruntime`.

## 4. Beneficios esperados

- Mayor precision sobre imagenes sin metadatos sin depender unicamente de ELA/Laplaciano o del VLM.

## 5. Riesgos, coste y dependencias

- +80-150 MB opcionales en disco; riesgo de falsos positivos tras recomposicion fuerte de JPEG en redes sociales.

## 6. Alternativas o enfoques posibles

Mantener la descarga opcional bajo demanda igual que `OnnxAITextClassifier` en `ai_detector.py`.

## 7. Criterio de activacion o cierre

- **Condiciones para pasar a planificacion:** Seleccionar un modelo abierto Apache 2.0/MIT con hash SHA-256 verificado.
- **Referencias vinculadas:** [`ADR-006`](../../DECISIONES/ADR-006-detector-ia-hibrido-opcion-d.md)
