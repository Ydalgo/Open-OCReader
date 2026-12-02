# Modulo: Interfaz Grafica, Accesibilidad, i18n y CLI

## 1. Identificacion del componente

- **Nombre:** Suite de Interfaces de Escritorio (Qt 6 + Tkinter), CLI, Accesibilidad e i18n
- **Identificador:** `MOD-GUI-A11Y`
- **Version:** `0.3.2`
- **Fecha de creacion:** `2026-11-19`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/gui_qt.py`, `src/open_ocreader/gui.py`, `src/open_ocreader/gui_common.py`, `src/open_ocreader/accessibility.py`, `src/open_ocreader/i18n.py`, `src/ocr_tool.py`, `src/Open_OCReader.pyw`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

Ofrecer una experiencia de escritorio accesible (WCAG AAA, dislexia, TTS offline), responsiva, multilingue y rapida de abrir, junto con una CLI completa para automatizacion por lotes.

## 3. Analisis de alternativas y decisiones

Motor dual `PySide6` (Qt 6) principal + Tkinter respaldo, con 4 pestanas principales y desplegable contextual en `Conversion y Herramientas`. Ver [`ADR-002`](../DECISIONES/ADR-002-migracion-qt6-y-pestana-unificada.md) y [`ADR-003`](../DECISIONES/ADR-003-arranque-diferido-pep562-y-lanzador.md).

## 4. Funcionamiento interno

- **`gui_qt.py`:** `OpenOCReaderQtWindow` organiza 4 pestanas (`tab_convert`, `tab_translate`, `tab_chat`, `tab_anonymize`). `tab_convert` usa `tool_action_combo` + `QStackedWidget` (`convert`, `pdf_*`, `ai_vision`, `ai_detect`). `tab_chat` oculta `input_group`, integra `_ChatDocsListWidget` (drag & drop + checkboxes), `QTextBrowser` (`_markdown_to_html`) y `_ChatInputEdit` (`Enter` envia, `Shift+Enter` nueva linea).
- **`accessibility.py`:** `AccessibilityConfig` persistida en `config/accessibility.json`, 6 paletas (`auto`, `light`, `dark`, `high_contrast_dark`, `high_contrast_light`, `dyslexia_cream`), TTS local (`pyttsx3` / SAPI / `spd-say` / `say`).
- **`i18n.py`:** Diccionario `STRINGS` en 7 idiomas (`es`, `en`, `sv`, `fr`, `de`, `pt`, `it`).
- **`ocr_tool.py`:** CLI con `--format`, `--ai {summarize,translate,anonymize,ask,detect_ai}`, `--handwriting`, `--force-ocr`, `--governance-report`.

## 5. Algoritmos y logica de decision

- `FlowLayout`: distribuye widgets en filas dinamicas segun `avail_w`.
- `_relayout_responsive()`: alterna `chat_splitter` entre horizontal (`width >= 960`) y vertical (`width < 960`).

## 6. Eleccion tecnologica

- `PySide6` (Qt 6), `tkinter` (stdlib respaldo), `argparse`, `windnd`/`pywin32` (opcional Windows).

## 7. Seguridad, rendimiento y mantenimiento

- Instancia unica mediante Mutex en Windows (`Global\OpenOCReader_SingleInstance_Mutex_v1`) o `fcntl.flock` en Unix (`gui_common.py`).
- Arranque medido en `0.943 s` sin modulos pesados en `sys.modules`.

## 8. Integracion y pruebas

- Verificado en offscreen: 4 pestanas, filtro de acciones por formato (`.xlsx` vs `.pdf` vs `.png`), `Chat Docs` con checkboxes y ocultamiento de `input_group`, temas y cambio de idioma.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 0.3.1 | 2026-11-20 | `gui_qt.py` Qt 6 + `accessibility.py` + iconos `QPainter` | HiDPI y WCAG AAA | GUI moderna |
| 0.3.2 | 2026-12-02 | Pestana unificada, nuevo `Chat Docs`, `ai_detect` y lazy load | Usabilidad y velocidad | Arranque <1 s |

## 10. Referencias y trazabilidad

- **ADRs:** [`ADR-002`](../DECISIONES/ADR-002-migracion-qt6-y-pestana-unificada.md), [`ADR-003`](../DECISIONES/ADR-003-arranque-diferido-pep562-y-lanzador.md)
