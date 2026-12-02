# ADR-002: Migracion a Qt 6 (PySide6) y Unificacion de Pestana con Desplegable Contextual

> **Regla Fundamental:** Explica la evolucion de la interfaz grafica desde Tkinter multipestana hacia Qt 6 (`PySide6`) con accesibilidad WCAG AAA, pestana unificada **Conversion y Herramientas** y **Chat Docs** redisenado.

## 1. Identificacion del componente

- **Nombre:** Interfaz Grafica Qt 6 (`PySide6`) con Pestana Unificada y Chat Multi-Panel
- **Identificador:** `ADR-002`
- **Version:** `2.0`
- **Fecha de creacion:** `2026-11-20`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/gui_qt.py`, `src/open_ocreader/gui.py`, `src/open_ocreader/gui_common.py`, `src/open_ocreader/accessibility.py`, `src/open_ocreader/i18n.py`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

**¿Que problema queremos resolver?**
1. Tkinter presentaba limitaciones de renderizado HiDPI en Windows, fuentes y controles recortados y ausencia de accesibilidad nativa avanzada.
2. Tener 6 pestanas separadas (`Conversion`, `Traducir`, `Chat Docs`, `IA y Vision`, `Anonimizar`, `Herram. PDF`) dispersaba acciones que dependen del tipo de fichero cargado (por ejemplo, mostrar herramientas PDF cuando se carga una hoja de calculo) y dejaba una zona de arrastre global redundante en `Chat Docs`.

**¿Por que es necesario?**
Mejora la usabilidad, evita que el usuario intente aplicar herramientas incompatibles sobre un formato y ofrece una experiencia moderna en el chat documental.

**¿Que ocurriria si no existiese?**
Errores de flujo al intentar ejecutar herramientas PDF sobre Excel/Word, exceso de pestanas y mala legibilidad en pantallas HiDPI o para usuarios con baja vision.

**Objetivo principal:**
Consolidar `PySide6` como motor GUI principal (`--gui-engine auto|qt|tk`), reducir a 4 pestanas principales y adaptar dinamicamente las opciones disponibles segun el formato del fichero de entrada.

**Objetivos secundarios:**
- Integrar el arrastre de ficheros directamente en la lista de documentos de `Chat Docs` ocultando `input_group` en esa pestana.
- Soportar 6 temas accesibles (incluyendo Alto Contraste WCAG AAA >=15:1 y Crema Dislexia), zoom global 90%-180% y TTS offline.

## 3. Analisis de alternativas y decisiones

**Soluciones consideradas:**
1. **Mantener solo Tkinter:** Sin dependencias extra, pero apariencia anticuada y mal soporte HiDPI/accesibilidad.
2. **Interfaz Web Electron/Tauri:** Demasiado consumo de RAM/disco adicional.
3. **PySide6 (Qt 6) principal + Tkinter respaldo + pestana unificada con `QStackedWidget`:** Nativo en Windows/Linux/macOS, iconos vectoriales `QPainter`, `FlowLayout`, `QSplitter` y cambio instantaneo de panel segun la accion seleccionada en `tool_action_combo`.

**Solucion elegida:**
Alternativa 3 (`gui_qt.py` como motor principal con respaldo `gui.py` Tkinter).

**Justificacion de la decision:**
Qt 6 resuelve HiDPI, lectores de pantalla (`accessibleName`), estilos QSS accesibles y widgets ricos (`QTextBrowser` con tablas HTML para hojas de calculo y tarjetas de chat, `QPlainTextEdit` para compositor multilinea) sin sobrecargar la memoria.

**Soluciones descartadas:**
Electron/CEF (descartado por consumo) y mantener `IA y Vision` y `Herram. PDF` como pestanas aisladas (descartado por fragmentacion de flujo).

**Consecuencias de la decision:**
`gui.py` se mantiene como respaldo ligero; las nuevas capacidades avanzadas (desplegable unificado por formato, detector de IA y nuevo `Chat Docs`) residen en `gui_qt.py`.

## 4. Funcionamiento interno

**Descripcion general:**
`OpenOCReaderQtWindow` crea 4 pestanas:
1. `Conversion y Herramientas` (`tab_convert`)
2. `Traducir` (`tab_translate`)
3. `Chat Docs` (`tab_chat`)
4. `Anonimizar` (`tab_anonymize`)

Al cargar ficheros (`_set_input_paths`), `_refresh_available_tools_for_inputs()` clasifica las extensiones con `classify_file_category()`, actualiza la insignia `tools_detected_badge` y puebla `tool_action_combo` solo con las acciones validas. Al cambiar de accion, `_on_tool_action_changed()` conmuta la pagina del `QStackedWidget` (`tool_options_stack`). En `_on_tab_changed()`, `input_group` se oculta automaticamente cuando `tab_chat` esta activa.

**Diagrama de funcionamiento:**
```mermaid
flowchart TD
    INP["Ficheros cargados"] --> CAT["classify_file_category()"]
    CAT -->|"pdf"| P_OPT["Convertir + Herram. PDF + Vision/IA + Detector IA"]
    CAT -->|"spreadsheet / office_doc"| O_OPT["Convertir directo + Extraccion/IA + Detector IA (sin PDF tools ni OCR)"]
    CAT -->|"image"| I_OPT["Convertir OCR + Vision/IA + Detector IA Imagen"]
    P_OPT --> STK["QStackedWidget (tool_options_stack)"]
    O_OPT --> STK
    I_OPT --> STK
```

## 5. Algoritmos y logica de decision

**Nombre del algoritmo:** Filtrado contextual de herramientas por categoria de entrada y layout responsivo
**Objetivo:** Mostrar unicamente acciones compatibles y evitar recortes en cualquier resolucion o nivel de zoom.
**Principio de funcionamiento:** Conjuntos de categorias `cats = {classify_file_category(p) for p in paths}` determinan las entradas de `tool_action_combo` y la visibilidad de checkboxes OCR/manuscrito; `_relayout_responsive()` cambia `chat_splitter` entre `Qt.Horizontal` (`width >= 960`) y `Qt.Vertical` (`width < 960`).
**Casos especiales:** En lotes mixtos que incluyen algun PDF, se muestran las herramientas PDF etiquetadas `(solo PDFs del lote)`.
**Limitaciones conocidas:** Si se cambia `gui_common.py`, hay que mantener compatibilidad con el respaldo `gui.py`.

## 6. Eleccion tecnologica

- **Lenguaje y framework:** Python + `PySide6` (Qt 6.7+).
- **Widgets clave:** `FlowLayout` propio, `_AdaptiveColumns`, `_ChatDocsListWidget` (subclase `QListWidget` con drag & drop y `paintEvent`), `_ChatInputEdit` (`QPlainTextEdit` con `Enter`/`Shift+Enter`), `QTextBrowser` con conversor ligero Markdown->HTML (`_markdown_to_html`), `QSplitter`, `QStackedWidget`.

## 7. Seguridad, rendimiento y mantenimiento

- **Seguridad:** `_html.escape` obligatorio antes de inyectar contenido de usuario o documentos en `QTextBrowser` (prevencion XSS en widgets HTML).
- **Rendimiento:** Los workers se ejecutan en hilos secundarios via `_run_bg()` entregando senales Qt `QueuedConnection`; la generacion de iconos ocurre una sola vez por cambio de tema.
- **Mantenimiento:** Constantes y textos legales compartidos en `gui_common.py`; cadenas multiidioma en `i18n.py`.

## 8. Integracion y pruebas

- Validado en entorno `QT_QPA_PLATFORM=offscreen` verificando exactamente 4 pestanas, ocultamiento de `input_group` en `tab_chat`, filtrado del desplegable al cargar `.xlsx` vs `.pdf`, cambio de temas (`high_contrast_dark`, `dyslexia_cream`, `light`) e idiomas (`es`, `en`).

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 1.0 | 2026-11-20 | Introduccion de `gui_qt.py` con 6 pestanas | HiDPI y accesibilidad | Motor principal Qt 6 |
| 2.0 | 2026-12-02 | Unificacion en 4 pestanas, desplegable por formato y nuevo `Chat Docs` | Flujo limpio sin opciones invalidas | Mejora UX integral |

## 10. Referencias y trazabilidad

- **Decisiones relacionadas:** [`ADR-003`](ADR-003-arranque-diferido-pep562-y-lanzador.md), [`ADR-004`](ADR-004-soporte-universal-ofimatica-y-hojas-calculo.md), [`ADR-005`](ADR-005-rag-hibrido-ast-sqlite-wal-y-selector-docs.md)
- **Modulos relacionados:** [`interfaz_grafica_y_accesibilidad.md`](../MODULOS/interfaz_grafica_y_accesibilidad.md)
- **Pruebas relacionadas:** [`estrategia_pruebas.md`](../PRUEBAS/estrategia_pruebas.md)
