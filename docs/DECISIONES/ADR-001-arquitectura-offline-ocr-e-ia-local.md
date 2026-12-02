# ADR-001: Arquitectura 100 % Offline, Separacion OCR/IA y Perfiles Dinamicos de Hardware

> **Regla Fundamental:** Este documento explica que es la arquitectura base de Open OCReader, por que existe, que alternativas hubo, que se eligio, como funciona, que algoritmos y tecnologias usa, sus riesgos, pruebas y evolucion.

## 1. Identificacion del componente

- **Nombre:** Arquitectura 100 % Local OCR Determinista + IA Multimodal Adaptativa
- **Identificador:** `ADR-001`
- **Version:** `1.0`
- **Fecha de creacion:** `2026-11-19`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/engine.py`, `src/open_ocreader/document_loader.py`, `src/open_ocreader/ai/hardware.py`, `src/open_ocreader/ai/runtime_manager.py`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

**¿Que problema queremos resolver?**
Digitalizar, traducir, resumir y consultar documentos confidenciales (nominas, contratos, expedientes administrativos) sin enviar ni un byte a APIs en la nube y adaptandose a equipos muy heterogeneos (desde portatiles de 4 GB RAM hasta estaciones con GPU Vulkan/Metal).

**¿Por que es necesario?**
Las soluciones SaaS vulneran requisitos estrictos de RGPD, LOPDGDD y Esquema Nacional de Seguridad (ENS) en redes aisladas (*air-gapped*). Ademas, usar un LLM multimodal pesado para OCR impreso convencional es lento e innecesario cuando el PDF ya contiene texto o cuando basta un OCR determinista ligero.

**¿Que ocurriria si no existiese?**
La aplicacion fallaria por falta de memoria en equipos modestos, desperdiciaria tiempo ejecutando OCR sobre PDFs nativos buscables o requeriria conexion a Internet.

**Objetivo principal:**
Separar el OCR determinista (`RapidOCR` sobre ONNX Runtime) de la IA generativa local (`llama.cpp` + `Qwen3-VL` + `BGE-M3`) vinculada automaticamente al hardware detectado.

**Objetivos secundarios:**
- Omitir OCR en paginas PDF que ya tienen texto buscable embebido.
- Mantener el servidor `llama-server` residente en memoria con respaldo automatico GPU -> CPU.

## 3. Analisis de alternativas y decisiones

**Soluciones consideradas:**
1. **APIs en la nube (OpenAI/Anthropic/Google Vision):** Alta precision, pero cero privacidad local, coste recurrente e incompatible con entornos *air-gapped*.
2. **Solo Tesseract OCR + sin IA:** Ligero, pero incapaz de transcribir manuscritos complejos, resumir, traducir contextualmente o responder preguntas.
3. **PyTorch + HuggingFace Transformers local:** Ecosistema pesado (>3-6 GB en dependencias CUDA/Torch), arranque lento y dificil empaquetado portable MSI/EXE.
4. **RapidOCR (ONNX) + `llama.cpp` (`llama-server` GGUF) vinculado a perfil hardware:** Binarios nativos ligeros (`Vulkan`/`Metal`/`CPU`), cuantizacion `Q4_K_M`, sin PyTorch y con degradacion gradual segun RAM.

**Solucion elegida:**
Alternativa 4: `RapidOCR` para OCR estructural rapido + `llama.cpp` gestionado por `LlamaRuntimeManager` con modelos GGUF oficiales verificados por SHA-256 (`Qwen3-VL-4B` / `2B` + `BGE-M3`).

**Justificacion de la eleccion:**
Permite ejecutar todo en local bajo GNU GPL v3.0, reduce el tamano distribuible, soporta aceleracion Vulkan/Metal sin instalar CUDA Toolkit y evita OOM mediante 5 perfiles de hardware.

**Soluciones descartadas:**
APIs cloud (por privacidad/ENS) y PyTorch/Transformers (por tamano y complejidad de distribucion offline).

**Consecuencias de la decision:**
Se requiere gestionar la descarga verificada de binarios `llama.cpp` y modelos GGUF en `bin/` y `models/`, pero el nucleo OCR y ofimatico funciona incluso con `< 4 GB` de RAM sin IA.

## 4. Funcionamiento interno

**Descripcion general:**
Al analizar un documento, `DocumentLoader.inspect_pdf_text()` comprueba primero con `PyMuPDF` (o `pypdfium2`) si cada pagina tiene al menos `MIN_EMBEDDED_TEXT_CHARS = 15` caracteres alfanumericos. Solo las paginas escaneadas o imagenes pasan por `OCREngine` (`RapidOCR`). Para tareas de vision manuscrita o LLM, `get_hardware_profile()` selecciona el perfil y `LlamaRuntimeManager` levanta `llama-server` en puerto local aleatorio (`127.0.0.1:8089+`) autenticado con `--api-key-file`.

**Flujo de ejecucion:**
1. Validacion de entrada (`validate_input_file`).
2. Deteccion de categoria (`pdf`, `image`, `spreadsheet`, `office_doc`, `text`).
3. En PDF, inspeccion de texto nativo por pagina; OCR selectivo solo donde falta texto.
4. Si se invoca IA, deteccion de perfil (`get_hardware_profile`), verificacion de binario/modelos y arranque de `llama-server` (con fallback automatico GPU Vulkan -> CPU si falla).

**Entradas / Procesamiento / Salidas:**
- Entradas: rutas a documentos o imagenes validadas.
- Procesamiento: OCR ONNX, extraccion nativa o inferencia HTTP local SSE contra `llama-server`.
- Salidas: `PageData`, `ConversionResult` o texto/respuestas generadas.

**Dependencias internas y externas:**
`rapidocr-onnxruntime`, `pymupdf`, `pypdfium2`, `psutil`, `llama.cpp` (`llama-server`).

**Diagrama de funcionamiento:**
```mermaid
flowchart LR
    IN["Fichero entrada"] --> VAL["validate_input_file()"]
    VAL -->|"PDF"| INSP["inspect_pdf_text()"]
    INSP -->|"Texto >= 15 chars"| NAT["Extraccion nativa 0 ms OCR"]
    INSP -->|"Escaneado / force_ocr"| OCR["RapidOCR ONNX"]
    VAL -->|"Manuscrito / Resumen / Q&A"| HW["get_hardware_profile()"]
    HW --> RT["LlamaRuntimeManager (llama-server)"]
```

## 5. Algoritmos y logica de decision

**Nombre del algoritmo:** Deteccion de texto buscable y seleccion de perfil `AITierSpec`
**Objetivo:** Evitar OCR redundante y prevenir errores de memoria en equipos modestos.
**Principio de funcionamiento:** Umbral de caracteres alfanumericos por pagina y clasificacion por RAM total + disponibilidad de Vulkan/Metal.
**Variables y parametros:** `MIN_EMBEDDED_TEXT_CHARS = 15`, `ram_total_gb`, `has_vulkan`, `has_metal`, `n_gpu_layers` (`99` GPU / `0` CPU).
**Criterios de evaluacion y ponderaciones:** Ver ficha [`seleccion_hardware_y_perfiles_ia.md`](../ALGORITMOS/seleccion_hardware_y_perfiles_ia.md).
**Ejemplo practico:** Un equipo Windows con 31.6 GB RAM y `vulkan-1.dll` obtiene perfil `pro` (`Qwen3-VL-4B-Instruct-Q4_K_M`, `BGE-M3` residente, `n_ctx=8192`, `max_chat_docs=50`, `ngl=99`).
**Casos especiales:** Si falla el arranque Vulkan de `llama-server`, `_launch_server_process` descarga/selecciona el binario `win-cpu-x64` y reintenta con `force_cpu=True`.
**Limitaciones conocidas:** Con `< 4 GB` RAM (`ocr_only`), las pestanas/acciones generativas quedan deshabilitadas para evitar cuelgues del sistema.

## 6. Eleccion tecnologica

- **Lenguaje:** Python 3.12 (ecosistema maduro de PDF/OCR y facilidad multiplataforma).
- **Bibliotecas:** `rapidocr-onnxruntime`, `PyMuPDF`, `pypdfium2`, `psutil`, `llama.cpp` (C++ nativo).
- **Alternativas:** Tesseract C++ (menor precision en tablas/espanol que PaddleOCR/RapidOCR), Ollama (requiere instalacion externa del daemon, frente a `llama-server` embebido portable en `bin/`).

## 7. Seguridad, rendimiento y mantenimiento

- **Seguridad:** Verificacion SHA-256 obligatoria (`MODEL_SHA256`) en `LlamaRuntimeManager`, clave API efimera por fichero privado (`0600`) en `--api-key-file` y binding estricto a `127.0.0.1`.
- **Rendimiento:** Singleton en `OCREngine` y `LlamaRuntimeManager`; cierre automatico de procesos huerfanos al iniciar y `atexit.register(self.stop_server)`.
- **Mantenimiento:** Binarios y modelos desacoplados en `bin/<platform_key>/` y `models/`.

## 8. Integracion y pruebas

- Integrado en CLI (`ocr_tool.py`), GUI (`gui_qt.py`, `gui.py`) y API REST (`server/api.py`).
- Verificado mediante deteccion real de perfil (`31.6 GB, vulkan -> pro`), extraccion nativa sin OCR en PDFs generados con ReportLab y fallback seguro en ausencia de modelos.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 1.0 | 2026-11-19 | Separacion Fase 1 (RapidOCR) y Fase 2 (`llama.cpp`) | Privacidad offline | Base del proyecto |
| 1.1 | 2026-11-19 | Perfiles de hardware 5 niveles + BGE-M3 + SHA-256 | Evitar OOM y asegurar integridad | Estabilidad en 4-32 GB |

## 10. Referencias y trazabilidad

- **Decisiones relacionadas:** [`ADR-003`](ADR-003-arranque-diferido-pep562-y-lanzador.md), [`ADR-007`](ADR-007-seguridad-ens-y-servidor-api-rest.md)
- **Modulos relacionados:** [`nucleo_ocr_y_conversion.md`](../MODULOS/nucleo_ocr_y_conversion.md), [`motor_ia_y_runtime.md`](../MODULOS/motor_ia_y_runtime.md)
- **Algoritmos relacionados:** [`seleccion_hardware_y_perfiles_ia.md`](../ALGORITMOS/seleccion_hardware_y_perfiles_ia.md)
