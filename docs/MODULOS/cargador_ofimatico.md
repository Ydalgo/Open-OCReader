# Modulo: Cargador y Conversor Ofimatico (`office_loader.py`)

## 1. Identificacion del componente

- **Nombre:** Cargador y Conversor Nativo Ofimatico y de Hojas de Calculo
- **Identificador:** `MOD-OFFICE-LOADER`
- **Version:** `1.0`
- **Fecha de creacion:** `2026-12-02`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/office_loader.py`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

**¿Que problema queremos resolver?**
Permitir que hojas de calculo (`.xlsx`, `.xlsm`, `.xls`, `.ods`, `.csv`, `.tsv`) y documentos ofimaticos/texto (`.docx`, `.odt`, `.pptx`, `.odp`, `.rtf`, `.epub`, `.doc`, `.ppt`, `.txt`, `.md`, `.markdown`, `.html`, `.htm`, `.xml`, `.json`) funcionen de forma nativa en Conversion, Traduccion, Chat Docs, Anonimizacion y Detector IA.

## 3. Analisis de alternativas y decisiones

Se opto por lectores/escritores puros Python (`zipfile` + `ET` + `html.parser` + decodificador RTF propio) junto con `openpyxl`, `python-docx` y `reportlab` ya incluidos en el proyecto. Ver [`ADR-004`](../DECISIONES/ADR-004-soporte-universal-ofimatica-y-hojas-calculo.md).

## 4. Funcionamiento interno

- `classify_file_category(path_or_ext)`: devuelve `"pdf"`, `"image"`, `"spreadsheet"`, `"office_doc"` o `"text"`.
- `extract_office_content(file_path, progress_cb)`: valida con `validate_input_file()`, extrae tablas y secciones y devuelve `OfficeDocument(file_path, category, title, text, sheets, sections, page_count)`.
- `convert_office_document(doc, output_path, output_format, pdfa)`: exporta a `xlsx`, `ods`, `csv`, `docx`, `odt`, `pdf`, `pdfa`, `epub`, `txt`, `json`.

## 5. Algoritmos y logica de decision

- Recorte de celdas/filas vacias finales (`_trim_table`).
- Formateo tabular Markdown con repeticion de cabecera cada 60 filas (`_rows_to_markdown`) para mantener contexto en nodos AST.
- Orientacion `landscape(A4)` automatica en `_export_office_pdf()` cuando `max_cols > 6` y registro de fuente TTF Unicode del sistema (`arial.ttf`, `segoeui.ttf`, `DejaVuSans.ttf`).

## 6. Eleccion tecnologica

- `openpyxl` (`read_only=True, data_only=True`), `python-docx`, `reportlab.platypus`, `zipfile`, `xml.etree.ElementTree`, `csv`, `html.parser`.

## 7. Seguridad, rendimiento y mantenimiento

- Topes defensivos: `MAX_SPREADSHEET_ROWS = 50_000`, `MAX_SPREADSHEET_COLS = 200`, `MAX_EMPTY_REPEAT = 50`, `_check_zip_limits()`, `_safe_zip_read()` (64 MB max por miembro XML) y `sanitize_spreadsheet_text()`.
- Deuda conocida: `.doc`/`.ppt` requieren `soffice`/`libreoffice` instalado; `.xls` binario clasico requiere `xlrd` si no es export HTML/XML.

## 8. Integracion y pruebas

- Integrado en `document_loader.py`, `converter.py` y `gui_qt.py`. Validado con conversiones y extraccion sobre `.xlsx`, `.ods`, `.csv`, `.docx`, `.odt`, `.pptx`, `.rtf`, `.html`, `.txt`.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 1.0 | 2026-12-02 | Creacion inicial de `office_loader.py` | Soporte ofimatico completo | 21 formatos admitidos |

## 10. Referencias y trazabilidad

- **ADRs:** [`ADR-004`](../DECISIONES/ADR-004-soporte-universal-ofimatica-y-hojas-calculo.md)
- **Modulos:** [`nucleo_ocr_y_conversion.md`](nucleo_ocr_y_conversion.md)
