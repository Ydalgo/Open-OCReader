# ADR-006: Detector de Generacion por IA Hibrido (Opcion D + ONNX Opcional + Imagenes)

> **Regla Fundamental:** Explica el diseno del detector 100 % local de contenido generado por IA para documentos e imagenes, sus senales, alternativas y salvaguardas eticas.

## 1. Identificacion del componente

- **Nombre:** Detector Multisenal de Generacion por IA (Documentos e Imagenes)
- **Identificador:** `ADR-006`
- **Version:** `1.0`
- **Fecha de creacion:** `2026-12-02`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/ai/ai_detector.py`, `src/open_ocreader/ai/runtime_manager.py` (`evaluate_prompt_logprobs`), `src/open_ocreader/gui_qt.py`, `src/ocr_tool.py`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

**¿Que problema queremos resolver?**
Determinar que porcentaje aproximado de un documento parece generado por IA vs redactado por un humano y senalar que bloques concretos son sospechosos (por ejemplo, un trabajo 20 % humano / 80 % IA), ademas de ofrecer una comprobacion basica para imagenes, todo 100 % offline.

**¿Por que es necesario?**
Ningun detector externo en la nube respeta la privacidad documental ni funciona sin red; ademas, un usuario necesita saber **donde** estan los indicios y **por que**, junto con un aviso claro de limitaciones (EU AI Act).

**Objetivo principal:**
Ofrecer deteccion local por defecto con **0 MB de descarga extra** (Estilometria + Perplejidad `llama-server`) y permitir sumar opcionalmente un clasificador neuronal **ONNX** bajo demanda en `models/ai_detector_onnx/`.

## 3. Analisis de alternativas y decisiones

**Soluciones consideradas:**
1. **Opcion A (Solo estilometria Python):** 0 MB, instantanea, pero menor precision (~65-75 %) sin perplejidad.
2. **Opcion B (Perplejidad `llama.cpp` + Estilometria):** 0 MB extra (reutiliza `Qwen3-VL`), alta precision (~80-88 %), degrada a A si no hay modelo.
3. **Opcion C (Solo clasificador ONNX dedicado):** ~200-300 MB obligatorios desde el inicio.
4. **Opcion D (Combinado: Opcion B de serie + ONNX opcional + comprobacion basica de imagenes):** Cero coste inicial en disco, maxima flexibilidad y soporte offline/*air-gapped*.

**Solucion elegida:**
Opcion D (`AIDetector` + `OnnxAITextClassifier` opcional + `analyze_image`).

## 4. Funcionamiento interno

- **Documentos:** Segmentacion en bloques de ~40-200 palabras -> Nivel 1 (Estilometria: burstiness, MATTR, trigramas, frases LLM ES/EN, Unicode invisible, listas simetricas, metadatos PDF/DOCX) -> Nivel 2 (Perplejidad via `evaluate_prompt_logprobs` o fallback por lotes `Qwen3-VL`) -> Nivel 3 opcional (`OnnxAITextClassifier` en `CPUExecutionProvider` con `tokenizers`) -> Fusion ponderada por palabras y deteccion de contraste intra-documento (`max_p - min_p >= 28.0`).
- **Imagenes:** Capa 1 (metadatos EXIF, C2PA, `trainedAlgorithmicMedia`, chunks PNG `parameters`/`prompt`/`workflow`) -> Capa 2 (ELA JPEG Q=90 + varianza Laplaciana OpenCV) -> Capa 3 opcional (`Qwen3-VL` vision).

## 5. Algoritmos y logica de decision

Ver ficha completa [`deteccion_ia_multisenal.md`](../ALGORITMOS/deteccion_ia_multisenal.md).

## 6. Eleccion tecnologica

- `onnxruntime` + `tokenizers` (ya presentes en el entorno por RapidOCR y huggingface-hub), `llama-server` (`/v1/completions` con `echo=True, logprobs=1` y fallback `/completion`), `cv2` + `numpy` + `PIL`, `reportlab` + `python-docx` para exportacion.

## 7. Seguridad, rendimiento y mantenimiento

- **Etica y EU AI Act:** Todo informe incluye `AI_DETECTOR_DISCLAIMER` recordando que el resultado es orientativo y requiere supervision humana.
- **Arranque:** Todo el modulo `ai_detector.py` se carga de forma diferida (PEP 562); comprobar si existe ONNX en disco solo inspecciona rutas sin importar `onnxruntime`.

## 8. Integracion y pruebas

- Integrado en pestana unificada (`ai_detect`) de `gui_qt.py` y `--ai detect_ai` en `ocr_tool.py`.
- Validado con documento mixto (bloque humano vs 4 bloques LLM), mock de `evaluate_prompt_logprobs`, PNG con chunk `parameters` de Stable Diffusion, exportacion a `.html`/`.pdf`/`.docx`/`.json` y visor Qt.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 1.0 | 2026-12-02 | Creacion de `ai_detector.py`, `evaluate_prompt_logprobs` e integracion UI/CLI | Deteccion local de autoria IA | Nueva capacidad forense offline |

## 10. Referencias y trazabilidad

- **Modulos relacionados:** [`detector_generacion_ia.md`](../MODULOS/detector_generacion_ia.md)
- **Algoritmos relacionados:** [`deteccion_ia_multisenal.md`](../ALGORITMOS/deteccion_ia_multisenal.md)
