# IDEA-004: Soporte Ofimatico Universal, Pestana Unificada y Chat Docs Selectivo

## 1. Identificacion de la idea

- **Titulo:** Soporte Ofimatico Universal, Pestana Unificada por Formato y Chat Docs con Selector `[DOC-N]`
- **Identificador:** `IDEA-004`
- **Fecha de propuesta:** `2026-12-02`
- **Estado:** Implementada
- **Prioridad estimada:** Alta
- **Area del sistema afectada:** `office_loader.py`, `security.py`, `converter.py`, `multi_doc_chat.py`, `gui_qt.py`

## 2. Origen y motivacion

**¿De donde surge la idea?**
Revision de usabilidad real de la aplicacion: incompatibilidad con hojas de calculo, dispersion de pestanas (`Conversion`, `Herram. PDF`, `IA y Vision`) y falta de selector en `Chat Docs` al preguntar por `[DOC-1]`.
**¿Que necesidad o mejora aborda?**
Unificar el flujo segun el formato del fichero, soportar hojas de calculo y ofimatica de forma nativa y aislar las consultas del chat.

## 3. Descripcion de la propuesta

Implementar `office_loader.py`, ampliar `security.py`, unificar las pestanas en `Conversion y Herramientas` con desplegable dinamico, integrar drag & drop + checkboxes en `Chat Docs` y anadir `selected_paths` + filtro `[DOC-N]` en `MultiDocumentChat.ask()`.

## 4. Beneficios esperados

- Arranque `< 1 s`, soporte de 21 formatos ofimaticos/texto y cero mezcla de documentos en Chat Docs.

## 5. Riesgos, coste y dependencias

- Sin nuevas dependencias obligatorias; mantenimiento acotado a `office_loader.py` y `gui_qt.py`.

## 6. Alternativas o enfoques posibles

Se implemento con lectores nativos Python + `openpyxl`/`python-docx`/`reportlab` y `QStackedWidget` en Qt 6.

## 7. Criterio de activacion o cierre

- **Cierre (Implementada 2026-12-02):** Verificada con `verify_changes.py` (`ALL_VERIFICATIONS_PASSED`).
- **Referencias vinculadas:** [`ADR-002`](../../DECISIONES/ADR-002-migracion-qt6-y-pestana-unificada.md), [`ADR-004`](../../DECISIONES/ADR-004-soporte-universal-ofimatica-y-hojas-calculo.md), [`ADR-005`](../../DECISIONES/ADR-005-rag-hibrido-ast-sqlite-wal-y-selector-docs.md)
