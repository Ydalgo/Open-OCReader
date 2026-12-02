# IDEA-006: Dependencia Obligatoria de PyTorch para Detector de IA Local

## 1. Identificacion de la idea

- **Titulo:** Uso de PyTorch + `transformers` como Motor del Detector de IA
- **Identificador:** `IDEA-006`
- **Fecha de propuesta:** `2026-12-02`
- **Estado:** Descartada
- **Prioridad estimada:** Baja
- **Area del sistema afectada:** `requirements.txt`, `Open_OCReader.spec`, `ai_detector.py`

## 2. Origen y motivacion

**¿De donde surge la idea?**
Evaluacion de alternativas tecnologicas para ejecutar clasificadores neuronales de texto generado por IA.
**¿Que necesidad o mejora aborda?**
Ejecutar modelos DeBERTa/XLM-RoBERTa localmente.

## 3. Descripcion de la propuesta

Incluir `torch` y `transformers` en las dependencias base del proyecto.

## 4. Beneficios esperados

- Acceso directo a pesos `.safetensors` de Hugging Face sin conversion previa.

## 5. Riesgos, coste y dependencias

- Incremento de **2 a 5 GB** en instaladores portables/MSI y tiempos de arranque mucho mayores (`Open_OCReader.spec` excluye expresamente `torch` y `transformers`).

## 6. Alternativas o enfoques posibles

Ejecutar el clasificador opcional en `onnxruntime` + `tokenizers` (ya instalados por RapidOCR y huggingface-hub) y usar `llama-server` para perplejidad.

## 7. Criterio de activacion o cierre

- **Motivo de descarte:** Inviable por peso, complejidad de empaquetado offline y redundancia frente a `onnxruntime` + `llama.cpp`.
- **Referencias vinculadas:** [`ADR-006`](../../DECISIONES/ADR-006-detector-ia-hibrido-opcion-d.md)
