# ADR-003: Arranque Diferido (PEP 562) y Optimizacion de Lanzadores

> **Regla Fundamental:** Documenta como se redujo el arranque de ~14-30 s a ~0,94 s eliminando importaciones pesadas en el inicio y llamadas redundantes en los scripts `.bat`.

## 1. Identificacion del componente

- **Nombre:** Sistema de Carga Diferida PEP 562 y Via Rapida de Lanzamiento
- **Identificador:** `ADR-003`
- **Version:** `1.0`
- **Fecha de creacion:** `2026-12-02`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/__init__.py`, `src/open_ocreader/ai/__init__.py`, `src/open_ocreader/ai/hardware.py`, `src/open_ocreader/ai/runtime_manager.py`, `src/open_ocreader/gui_qt.py`, `src/ocr_tool.py`, `Iniciar.bat`, `scripts/windows/ensure_python.bat`, `Open_OCReader.spec`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

**¿Que problema queremos resolver?**
El arranque de la interfaz grafica tardaba entre 14 y 30 segundos en frio porque:
1. `Iniciar.bat` ejecutaba `python -c "import open_ocreader, PySide6"` antes de lanzar `pythonw.exe`, cargando dos veces el paquete completo.
2. `open_ocreader/__init__.py` importaba de forma ansiosa `engine.py` (`rapidocr_onnxruntime`, `onnxruntime`, `numpy`), `document_loader.py` (`pypdfium2`, `pymupdf`, `PIL`), `converter.py` (`cv2`, `reportlab`, `pdf2docx`, `openpyxl`, `docx`) y `gui.py` (`tkinter`).
3. `open_ocreader/ai/__init__.py` importaba `runtime_manager.py`, que a su vez importaba `requests` y `huggingface_hub` al consultar solo `ai/hardware.py`.
4. `get_hardware_profile()` se ejecutaba varias veces sin cache y `gui_qt.py` construia los iconos vectoriales dos veces en `__init__()`.

**¿Por que es necesario?**
Un usuario de escritorio espera que la ventana aparezca en ~1 segundo, especialmente cuando solo va a realizar una conversion o abrir el chat.

**¿Que ocurriria si no existiese?**
Experiencia de arranque lenta y carga innecesaria en RAM de motores OCR/HTTP aunque no se utilicen.

**Objetivo principal:**
Diferir toda importacion pesada hasta el momento exacto en que el usuario ejecuta la accion correspondiente.

**Objetivos secundarios:**
- Mantener 100 % compatibilidad de API publica (`from open_ocreader import DocumentConverter`, etc.).
- Desactivar la compresion UPX en `Open_OCReader.spec` para evitar descompresion lenta en ejecutables compilados.

## 3. Analisis de alternativas y decisiones

**Soluciones consideradas:**
1. **Splash screen ocultando la lentitud:** Mejora percepcion, pero sigue consumiendo 15 s y cientos de MB en RAM.
2. **Carga diferida PEP 562 (`__getattr__`) + imports locales en workers + `find_spec` en `.bat`:** Elimina la causa raiz sin romper ningun import existente en CLI, tests o servidor.

**Solucion elegida:**
Alternativa 2 (PEP 562 + `@functools.lru_cache` + fast-path en `.bat`).

**Justificacion de la decision:**
PEP 562 es estandar nativo de Python (>=3.7), transparente para codigo cliente y facil de auditar midiendo `sys.modules` tras instanciar la ventana.

**Soluciones descartadas:**
Reescribir la arquitectura en multiproceso desde el arranque (complejidad innecesaria).

**Consecuencias de la decision:**
El primer uso de cada motor (OCR, conversion XLSX, descarga HF) asume su fraccion de carga (~0,3-0,8 s) bajo demanda en hilo secundario, mientras la ventana abre en `< 1 s`.

## 4. Funcionamiento interno

**Flujo de ejecucion al abrir `Iniciar.bat`:**
1. `ensure_python.bat` comprueba por via rapida `runtime\python\python.exe`, `.venv\Scripts\python.exe`, `D:\anaconda\python.exe` y `where python` (excluyendo `WindowsApps`) sin lanzar PowerShell.
2. `Iniciar.bat` verifica presencia con `importlib.util.find_spec('PySide6')` y `find_spec('open_ocreader')` (sin ejecutar codigos de inicializacion).
3. `Open_OCReader.pyw` llama a `launch_gui()` -> importa `gui_qt.py`.
4. `OpenOCReaderQtWindow` consulta `get_hardware_profile()` (cacheado con `@functools.lru_cache(maxsize=4)`), construye los iconos una sola vez en `_apply_theme_and_fonts()`, y difiere `check_portable_hardware_mismatch()` mediante `QTimer.singleShot(120, ...)`.

**Dependencias internas y externas:**
`importlib`, `functools.lru_cache`, `PySide6.QtCore.QTimer`.

## 5. Algoritmos y logica de decision

**Nombre del algoritmo:** Resolucion perezosa por tabla `_LAZY_EXPORTS` (PEP 562)
**Objetivo:** Resolver simbolos publicos bajo demanda y cachearlos en `globals()`.
**Principio de funcionamiento:** Cuando se accede a `open_ocreader.X` o `open_ocreader.ai.Y`, `__getattr__(name)` busca `(mod_path, attr)` en el diccionario, ejecuta `importlib.import_module` y guarda el atributo en `globals()[name]` para accesos posteriores O(1).
**Casos especiales:** `OpenOCReaderGUI` captura `ImportError` (entornos sin `tkinter`) devolviendo `None` igual que antes.
**Limitaciones conocidas:** `Open_OCReader.exe` compilado previamente en `dist/` tiene prioridad en `Iniciar.bat`; requiere recompilar con `Compilar_EXE.bat` para reflejar los cambios en el binario.

## 6. Eleccion tecnologica

- **Tecnologia:** Python PEP 562 (`__getattr__` a nivel de modulo), `importlib.util.find_spec`, `functools.lru_cache`.
- **Justificacion:** Cero dependencias externas, compatible con PyInstaller y Nuitka (declarando modulos en `hiddenimports` en `Open_OCReader.spec`).

## 7. Seguridad, rendimiento y mantenimiento

- **Seguridad:** No altera validaciones; `validate_input_file` sigue ejecutandose antes de procesar cualquier fichero.
- **Rendimiento medido (Python 3.12, `QT_QPA_PLATFORM=offscreen`):**
  - `import open_ocreader`: paso de `13.972 s` a **`0.006 s`**.
  - Arranque completo `OpenOCReaderQtWindow()`: **`0.943 s` – `1.048 s`**.
  - Modulos pesados en `sys.modules` al abrir la ventana: **`[]`** (`rapidocr_onnxruntime`, `onnxruntime`, `tokenizers`, `cv2`, `huggingface_hub`, `requests`, `openpyxl`, `tkinter`, `reportlab`, `docx`).

## 8. Integracion y pruebas

- Validado con script de profiling de importacion y asercion estricta sobre `sys.modules` tras instanciar `OpenOCReaderQtWindow()`.
- Validado `py_compile` en todos los modulos editados.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 1.0 | 2026-12-02 | PEP 562, `lru_cache`, `find_spec` en `.bat`, `upx=False` | Arranque excesivamente lento | Reduccion >10x en arranque |

## 10. Referencias y trazabilidad

- **Decisiones relacionadas:** [`ADR-001`](ADR-001-arquitectura-offline-ocr-e-ia-local.md), [`ADR-002`](ADR-002-migracion-qt6-y-pestana-unificada.md)
- **Pruebas relacionadas:** [`estrategia_pruebas.md`](../PRUEBAS/estrategia_pruebas.md)
