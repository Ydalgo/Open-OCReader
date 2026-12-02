# IDEA-003: Endpoint REST `/api/v1/ai/detect` y Vista en Web UI PWA

## 1. Identificacion de la idea

- **Titulo:** Exponer Detector de IA (Opcion D) en API REST y Web UI PWA
- **Identificador:** `IDEA-003`
- **Fecha de propuesta:** `2026-12-02`
- **Estado:** Planificada
- **Prioridad estimada:** Alta
- **Area del sistema afectada:** `src/open_ocreader/server/api.py`, `src/open_ocreader/server/web_ui.py`

## 2. Origen y motivacion

**¿De donde surge la idea?**
El detector de IA ya esta operativo en GUI Qt 6 y CLI (`--ai detect_ai`), pero aun no en la API REST/PWA.
**¿Que necesidad o mejora aborda?**
Permitir que clientes web en intranet y automatizaciones consulten el porcentaje de IA y los bloques sospechosos via HTTP JSON.

## 3. Descripcion de la propuesta

Anadir `POST /api/v1/ai/detect` en `server/api.py` autenticado con `_verify_api_key` devolviendo `AIDetectionReport` en JSON (o informe HTML/PDF) e integrar la tarjeta correspondiente en `web_ui.py`.

## 4. Beneficios esperados

- Paridad funcional entre escritorio, CLI y servidor Docker/PWA.

## 5. Riesgos, coste y dependencias

- Limitar concurrencia si `use_llm=True` para no saturar `llama-server` en peticiones simultaneas.

## 6. Alternativas o enfoques posibles

Ejecucion como trabajo asincrono en `/api/v1/jobs` o endpoint sincrono rapido con `use_llm` configurable.

## 7. Criterio de activacion o cierre

- **Condiciones para pasar a implementacion:** Validar concurrencia de `evaluate_prompt_logprobs` bajo peticiones HTTP.
- **Referencias vinculadas:** [`servidor_api_y_web_ui.md`](../../MODULOS/servidor_api_y_web_ui.md), [`detector_generacion_ia.md`](../../MODULOS/detector_generacion_ia.md)
