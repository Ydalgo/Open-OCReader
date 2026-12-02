# Algoritmo: Deteccion Multisenal de Generacion por IA (Opcion D)

## 1. Identificacion del componente

- **Nombre:** Fusion Estilometria + Perplejidad `llama.cpp` + Clasificador ONNX + Forense Imagenes
- **Identificador:** `ALG-AI-DETECT`
- **Version:** `1.0`
- **Fecha de creacion:** `2026-12-02`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/ai/ai_detector.py`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

Cuantificar la proporcion probable de texto generado por IA frente a texto humano dentro de un mismo documento y localizar exactamente los bloques sospechosos, ademas de evaluar indicios en imagenes, con 0 MB extra de serie.

## 3. Analisis de alternativas y decisiones

Se eligio fusion ponderada multisenal con calibracion suave sigmoide y deteccion de contraste intra-documento frente a clasificadores unicos opacos. Ver [`ADR-006`](../DECISIONES/ADR-006-detector-ia-hibrido-opcion-d.md).

## 4. Funcionamiento interno

1. `_segment_text_for_detection()` agrupa bloques de ~40-200 palabras (fusiona titulos `< 18` palabras y parte bloques `> 240` palabras por limites de frase).
2. Por cada segmento se calculan las senales disponibles: `stylometry_score`, `perplexity_score` (opcional), `onnx_score` (opcional).
3. Se fusionan las senales, se clasifica cada bloque (`ai_high >= 65.0`, `40.0 <= mixed < 65.0`, `human_likely < 40.0`) y se pondera el total por `word_count`.

## 5. Algoritmos y logica de decision

- **Nivel 1 — Estilometria (`_analyze_segment_stylometry`, base `32.0`):**
  - *Burstiness* (`std / mean` de longitudes de frase, con `>= 3` frases): `< 0.24` (`+24.0`), `< 0.34` (`+12.0`), `> 0.58` (`-16.0`).
  - Marcadores lexicos LLM (`_LLM_PHRASES_ES`, `_LLM_PHRASES_EN`): `+min(28.0, hits * 11.0)`.
  - Listas simetricas Markdown (`**Termino:**`): `+min(18.0, hits * 5.5)` si `>= 2`.
  - Rayas tipograficas `—`: `+min(10.0, count * 3.5)` si `>= 2`.
  - Unicode invisible (`\u200b`, `\u200c`, `\u200d`, `\u202f`, `\u00ad`, `\ufeff`): `+min(18.0, total * 6.0)`.
  - Repeticion de trigramas (`> 0.08`): `+8.0`.
  - Giros coloquiales / expresividad (`¿¡!?`, etc.): `-14.0`.
  - Proteccion tabular/numerica (`> 45 %` digitos o `> 55 %` lineas `|`): devuelve `25.0`.
- **Nivel 2 — Perplejidad (`_score_perplexity_with_llama`):**
  - `ppl = exp(-mean(logprobs))`
  - `base_score = sigmoid((14.5 - ppl) / 4.2) * 100.0`
  - Varianza local en ventanas de 12 tokens (`local_std`): si `< 0.25`, `+8.0`; si `> 0.55`, `-8.0`.
- **Nivel 3 — Clasificador ONNX (`OnnxAITextClassifier`):**
  - Softmax sobre logits del grafo ONNX (hasta 512 tokens) seleccionando clase IA desde `config.json` (`id2label`).
- **Ponderaciones de fusion:**
  - 3 motores: `0.25 * sty + 0.35 * ppl + 0.40 * onnx`
  - Opcion B (`sty + ppl`): `0.40 * sty + 0.60 * ppl`
  - `sty + onnx`: `0.35 * sty + 0.65 * onnx`
  - Solo `sty`: `1.00 * sty`
- **Global ponderado:** `ai_pct = sum(s.ai_probability * s.word_count) / sum(s.word_count)`. Si `total_words < 40`, atenua `0.5 * weighted_ai + 0.5 * 45.0`.
- **Contraste autoria mixta:** si `>= 3` segmentos (`>= 15` pal.) y `max_p - min_p >= 28.0`, emite alerta de autoria mixta.
- **Imagenes (`analyze_image`):**
  - Firma explicita (`trainedAlgorithmicMedia`, `Midjourney`, `DALL-E`, `Stable Diffusion`, `ComfyUI`, `Automatic1111`, `Adobe Firefly`, `Ideogram`, `SynthID`, chunks PNG `parameters`/`prompt`/`workflow`) -> `meta_score = 95.0` y `total_ai >= 88.0`.
  - EXIF de camara fisica (`Make`/`Model`) sin firma IA -> `meta_score = 20.0`.
  - ELA JPEG Q=90 + Laplaciano OpenCV (`ela_std < 2.2` y `lap_var < 120` -> `62.0`; `ela_std > 6.5` y `lap_var > 350` -> `32.0`).
  - Con revision visual `Qwen3-VL`: `0.35 * meta + 0.20 * forensic + 0.45 * vlm`; sin ella: `0.55 * meta + 0.45 * forensic`.
- **Ejemplo practico:** En `verify_ai_detector.py` (5 bloques: 1 humano + 4 IA), con estilometria pura el bloque humano dio `18.0 %` y los bloques IA promediaron `59.9 %`; con perplejidad mockeada (`ppl` alta variable vs baja uniforme), humano dio `13.9 %`, IA dio `84.0 %` y global `66.8 %`.
- **Limitaciones conocidas:** Textos muy cortos (`< 40` palabras), tablas numericas o textos altamente editados por humanos reducen la fiabilidad; las redes sociales borran EXIF/C2PA de imagenes.

## 6. Eleccion tecnologica

- Python `math`, `statistics`, `re`, `onnxruntime` (CPU), `tokenizers`, `cv2`, `numpy`, `Pillow`.

## 7. Seguridad, rendimiento y mantenimiento

- Tope de 40 bloques mas largos en evaluacion LLM para evitar tiempos excesivos en libros de cientos de paginas; `AI_DETECTOR_DISCLAIMER` obligatorio.

## 8. Integracion y pruebas

- Validado en `verify_ai_detector.py` con `ALL_AI_DETECTOR_TESTS_PASSED`.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 1.0 | 2026-12-02 | Implementacion completa Opción D + Imagenes | Deteccion local transparente | Informe por bloques |

## 10. Referencias y trazabilidad

- **ADRs:** [`ADR-006`](../DECISIONES/ADR-006-detector-ia-hibrido-opcion-d.md)
- **Modulos:** [`detector_generacion_ia.md`](../MODULOS/detector_generacion_ia.md)
