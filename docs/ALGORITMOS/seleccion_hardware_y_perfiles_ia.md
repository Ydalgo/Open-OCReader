# Algoritmo: Seleccion Dinamica de Hardware y Perfiles IA

## 1. Identificacion del componente

- **Nombre:** Clasificacion de Capacidad Hardware y Perfiles `AITierSpec`
- **Identificador:** `ALG-HW-TIER`
- **Version:** `1.1`
- **Fecha de creacion:** `2026-11-19`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/ai/hardware.py`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

Evitar que equipos con poca RAM sufran bloqueos o errores OOM al cargar modelos GGUF, aprovechando al maximo GPU Vulkan (Windows/Linux) o Apple Metal (macOS ARM64) cuando existen.

## 3. Analisis de alternativas y decisiones

Se eligieron 5 perfiles discretos determinados por RAM total y aceleracion GPU detectada mediante carga dinamica de `vulkan-1.dll`/`libvulkan.so.1` y `nvcuda.dll`/`nvidia-smi`. Ver [`ADR-001`](../DECISIONES/ADR-001-arquitectura-offline-ocr-e-ia-local.md).

## 4. Funcionamiento interno

`get_hardware_profile(force_cpu=False)` (cacheado con `@functools.lru_cache(maxsize=4)`) consulta `detect_ram_gb()` (`psutil` o `GlobalMemoryStatusEx` en Windows), detecta Vulkan/CUDA/Metal, asigna `platform_asset_key` y `n_gpu_layers` (`99` si GPU, `0` si CPU), y llama a `select_ai_tier()`.

## 5. Algoritmos y logica de decision

| Perfil (`tier_name`) | Umbral RAM total | Modelo VLM | Embeddings BGE-M3 | `n_ctx` | `max_chat_docs` |
| :--- | :---: | :--- | :--- | :---: | :---: |
| `pro` | `>= 15.0 GB` | `Qwen3-VL-4B (Q4_K_M)` | Activo residente | `8192` | `50` |
| `standard` | `>= 10.0 GB` | `Qwen3-VL-4B (Q4_K_M)` | Activo bajo demanda | `8192` | `25` |
| `light` | `>= 6.0 GB` | `Qwen3-VL-2B (Q4_K_M)` | Activo bajo demanda | `6144` | `10` |
| `ultra_light` | `>= 4.0 GB` | `Qwen3-VL-2B (Q4_K_M)` | Desactivado (solo BM25+AST) | `4096` | `5` |
| `ocr_only` | `< 4.0 GB` | Deshabilitado (`vlm_enabled=False`) | Desactivado | `0` | `0` |

- **Guardia anti-OOM en tiempo real:** `has_enough_ram_for_embeddings(min_free_gb=1.2)` comprueba memoria libre antes de levantar el servidor de embeddings (`embed_port=8095`).
- **Ejemplo practico:** En `31.6 GB` RAM con `vulkan-1.dll`, devuelve `HardwareProfile(..., backend='vulkan', platform_asset_key='win-vulkan-x64', n_gpu_layers=99, ai_tier=pro)`.

## 6. Eleccion tecnologica

- `psutil`, `ctypes`, `platform`, `socket`, `functools.lru_cache`.

## 7. Seguridad, rendimiento y mantenimiento

- `lru_cache` reduce llamadas repetidas de ~2 s en el primer chequeo a `0.000 s` en consultas siguientes.
- `find_free_port()` usa `SO_EXCLUSIVEADDRUSE` en Windows para evitar colisiones de puertos locales.

## 8. Integracion y pruebas

- Verificado en ejecucion directa (`31.6GB, vulkan -> pro`) y en `LlamaRuntimeManager.check_portable_hardware_mismatch()`.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 1.0 | 2026-11-19 | 5 perfiles dinamicos + anti-OOM | Estabilidad multi-hardware | Cero OOM |
| 1.1 | 2026-12-02 | `@functools.lru_cache(maxsize=4)` | Acelerar arranque | Eliminada redundancia |

## 10. Referencias y trazabilidad

- **ADRs:** [`ADR-001`](../DECISIONES/ADR-001-arquitectura-offline-ocr-e-ia-local.md), [`ADR-003`](../DECISIONES/ADR-003-arranque-diferido-pep562-y-lanzador.md)
- **Modulos:** [`motor_ia_y_runtime.md`](../MODULOS/motor_ia_y_runtime.md)
