# Modulo: Motor de IA, Hardware y Runtime (`ai/`)

## 1. Identificacion del componente

- **Nombre:** Gestor de Hardware, Runtime `llama.cpp` y Servicios Generativos Locales
- **Identificador:** `MOD-AI-RUNTIME`
- **Version:** `0.3.2`
- **Fecha de creacion:** `2026-11-19`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/ai/hardware.py`, `src/open_ocreader/ai/runtime_manager.py`, `src/open_ocreader/ai/guardrails.py`, `src/open_ocreader/ai/chunking.py`, `src/open_ocreader/ai/handwriting_ocr.py`, `src/open_ocreader/ai/translator.py`, `src/open_ocreader/ai/anonymizer.py`, `src/open_ocreader/ai/document_qa.py`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

Gestionar de forma portable y segura la ejecucion de modelos GGUF locales (`Qwen3-VL` y `BGE-M3`) sobre `llama-server` en Windows/Linux/macOS, junto con las tareas de transcripcion manuscrita, traduccion contextual, resumen Map-Reduce, Lectura Facil (UNE 153101 EX), Q&A y anonimizacion RGPD.

## 3. Analisis de alternativas y decisiones

Se eligio `llama.cpp` (`llama-server`) frente a runtimes Python pesados para permitir aceleracion Vulkan/Metal/CPU sin dependencias de compilador en el cliente. Ver [`ADR-001`](../DECISIONES/ADR-001-arquitectura-offline-ocr-e-ia-local.md) y [`ADR-003`](../DECISIONES/ADR-003-arranque-diferido-pep562-y-lanzador.md).

## 4. Funcionamiento interno

- **`hardware.py`:** `get_hardware_profile()` (cacheado con `lru_cache`) detecta SO, arquitectura, nucleos, RAM y soporte Vulkan/CUDA/Metal y devuelve `HardwareProfile` + `AITierSpec`.
- **`runtime_manager.py`:** `LlamaRuntimeManager` gestiona binarios `bin/<platform_key>/`, descargas verificadas por SHA-256 (`MODEL_SHA256`), arranque de `llama-server` con `--api-key-file` y `--cache-reuse 256`, servidor secundario de embeddings (`embed_port=8095`), `chat_completion()` en streaming SSE, `embed_texts()` y `evaluate_prompt_logprobs()`.
- **`guardrails.py`:** `build_system_prompt()` inyecta el Prompt Madre institucional (cortesia, neutralidad, idioma obligatorio).
- **`document_qa.py`:** `ask_with_references()`, `summarize()` y `summarize_easy_read()` (UNE 153101 EX) con Map-Reduce sobre AST.
- **`anonymizer.py`:** 12 expresiones regulares deterministas (IBAN, Tarjeta, NUSS, Email, DNI, NIE, CIF, Telefono, IP, Matricula, Nombre con tratamiento, Direccion) + refuerzo LLM opcional por chunks (`MAX_CHUNK_CHARS = 5500`).
- **`translator.py` y `handwriting_ocr.py`:** traduccion por chunks/cajas y transcripcion visual de manuscritos con `pil_image_to_base64_uri()`.

## 5. Algoritmos y logica de decision

Ver [`seleccion_hardware_y_perfiles_ia.md`](../ALGORITMOS/seleccion_hardware_y_perfiles_ia.md).

## 6. Eleccion tecnologica

- `llama.cpp` (`llama-server`), `requests` (importado diferido), `huggingface_hub` (importado diferido), `psutil`.

## 7. Seguridad, rendimiento y mantenimiento

- **Seguridad:** Verificacion SHA-256 incondicional (`verify_sha256`), tokens aleatorios en ficheros temporales `0600`, `sanitize_llm_input()` y URLs exclusivamente HTTPS.
- **Rendimiento:** `cache_prompt: True`, mini-lotes de 16 en `embed_texts()`, cierre de procesos huerfanos al iniciar.

## 8. Integracion y pruebas

- Validado `get_hardware_profile()` en entorno real (`31.6 GB, vulkan -> pro`) y arranque sin carga ansiosa de `requests`/`huggingface_hub`.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 0.2.0 | 2026-11-19 | `LlamaRuntimeManager`, traductor, QA, anonimizador | IA local | Suite completa offline |
| 0.3.1 | 2026-11-20 | `guardrails.py`, Lectura Facil, `sanitize_llm_input` | Etica y seguridad | Proteccion IPI |
| 0.3.2 | 2026-12-02 | `lru_cache`, imports diferidos, `evaluate_prompt_logprobs` | Arranque y detector IA | <1 s arranque y PPL real |

## 10. Referencias y trazabilidad

- **ADRs:** [`ADR-001`](../DECISIONES/ADR-001-arquitectura-offline-ocr-e-ia-local.md), [`ADR-003`](../DECISIONES/ADR-003-arranque-diferido-pep562-y-lanzador.md), [`ADR-006`](../DECISIONES/ADR-006-detector-ia-hibrido-opcion-d.md)
