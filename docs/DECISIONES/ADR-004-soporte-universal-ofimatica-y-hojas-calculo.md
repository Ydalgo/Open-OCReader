# ADR-004: Soporte Universal de Hojas de Calculo y Ficheros Ofimaticos

> **Regla Fundamental:** Explica por que Open OCReader amplio su soporte desde solo PDF/imagenes hacia todo tipo de hojas de calculo y documentos ofimaticos, que alternativas hubo y como funciona.

## 1. Identificacion del componente

- **Nombre:** Cargador y Conversor Nativo Ofimatico y de Hojas de Calculo
- **Identificador:** `ADR-004`
- **Version:** `1.0`
- **Fecha de creacion:** `2026-12-02`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/office_loader.py`, `src/open_ocreader/security.py`, `src/open_ocreader/document_loader.py`, `src/open_ocreader/converter.py`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

**¿Que problema queremos resolver?**
`ALLOWED_INPUT_EXTENSIONS` solo admitia PDF e imagenes (`png`, `jpg`, `tiff`, `bmp`, `webp`), rechazando hojas de calculo (`.xlsx`, `.ods`, `.csv`) y documentos ofimaticos (`.docx`, `.odt`, `.pptx`, `.rtf`, etc.) tanto en archivos adjuntos como en Chat Docs y conversion.

**¿Por que es necesario?**
En entornos de oficina y Administracion Publica, gran parte de la documentacion llega en Excel, Calc, Word, LibreOffice, PowerPoint o CSV.

**¿Que ocurriria si no existiese?**
El usuario tendria que convertir manualmente cada hoja de calculo o Word a PDF antes de poder consultarlo en Chat Docs, anonimizarlo, traducirlo o analizarlo.

**Objetivo principal:**
Admitir cualquier fichero ofimatico y hoja de calculo en validacion de seguridad, extraccion estructurada para RAG/IA y conversion directa entre formatos sin pasar por OCR.

**Objetivos secundarios:**
- No anadir dependencias externas pesadas ni romper el funcionamiento 100 % offline.
- Mantener la verificacion de Magic Bytes y limites anti-DoS/anti-bomba ZIP.

## 3. Analisis de alternativas y decisiones

**Soluciones consideradas:**
1. **Exigir LibreOffice (`soffice --headless`) para convertir todo a PDF:** Requiere instalacion externa (~500 MB) y es lento.
2. **Anadir `pandas`, `odfpy`, `striprtf`, `ebooklib`, `python-pptx`:** Multiplica dependencias en `offline_repo/wheels/`.
3. **Lectores y exportadores nativos en `office_loader.py`:** Reutiliza `openpyxl` y `python-docx` ya presentes e implementa lectores/escritores puros Python (`zipfile` + `xml.etree.ElementTree` + `html.parser`) para `.ods`, `.odt`, `.pptx`, `.odp`, `.epub`, `.rtf`, `.csv`/`.tsv` y texto/marcado.

**Solucion elegida:**
Alternativa 3 (`office_loader.py` con lectores/exportadores puros Python + `openpyxl`/`python-docx`).

**Justificacion de la eleccion:**
Cero dependencias nuevas obligatorias, arranque rapido, extraccion directa de tablas Markdown para el AST del chat y generacion PDF profesional con `reportlab.platypus` (orientacion horizontal automatica si >6 columnas).

**Soluciones descartadas:**
Dependencia obligatoria de LibreOffice o `pandas`.

**Consecuencias de la decision:**
Los formatos binarios heredados `.doc`/`.ppt` usan `soffice` si esta presente o indican guardar como `.docx`/`.pptx`/`.odt`; los `.xls` binarios clasicos usan `xlrd` si esta instalado o parser HTML si son exports ERP/banco.

## 4. Funcionamiento interno

**Flujo de ejecucion:**
1. `validate_input_file()` verifica extension en `ALLOWED_INPUT_EXTENSIONS`, tamano (`MAX_INPUT_FILE_BYTES = 100 MB`) y firma magica en los primeros 512 bytes (ZIP `PK..`, OLE2 `D0CF11E0...`, `{\rtf`, o texto sin bytes nulos salvo BOM UTF-16).
2. `classify_file_category()` clasifica en `"pdf"`, `"image"`, `"spreadsheet"`, `"office_doc"` o `"text"`.
3. `DocumentLoader.extract_text_smart()` y `DocumentConverter.convert()` / `translate_document()` delegan en `extract_office_content()` y `convert_office_document()`.

**Dependencias internas y externas:**
`openpyxl`, `python-docx`, `reportlab`, `zipfile`, `xml.etree.ElementTree`, `csv`, `html.parser`.

## 5. Algoritmos y logica de decision

**Nombre del algoritmo:** Normalizacion tabular con repeticion de cabecera y limites anti-bomba
**Objetivo:** Convertir hojas grandes o dispersas en Markdown util para AST/LLM sin bloquear RAM.
**Variables y parametros:** `MAX_SPREADSHEET_ROWS = 50_000`, `MAX_SPREADSHEET_COLS = 200`, `MAX_EMPTY_REPEAT = 50`.
**Principio de funcionamiento:** `_trim_table()` recorta filas/columnas vacias finales; `_rows_to_markdown()` repite la fila de cabecera cada 60 filas para mantener contexto en nodos AST; `_export_office_pdf()` selecciona `landscape(A4)` automaticamente cuando `max_cols > 6`.
**Casos especiales:** En `.ods` con `table:number-rows-repeated` o `table:number-columns-repeated` de valores vacios (tipico 1.048.576 filas en LibreOffice), se aplica tope `MAX_EMPTY_REPEAT = 50` y recorte inmediato.
**Limitaciones conocidas:** Formulas no evaluadas en `.xlsx` sin cache de valor (`data_only=True`) devuelven cadena vacia; `.doc`/`.ppt` binarios antiguos sin LibreOffice no se decodifican.

## 6. Eleccion tecnologica

- **Python stdlib (`zipfile`, `ET`, `csv`, `html.parser`):** Ligero, seguro con `_check_zip_limits()` frente a bombas de descompresion (`MAX_ARCHIVE_MEMBERS = 5000`, `MAX_ARCHIVE_TOTAL_BYTES = 2 GB`).
- **`openpyxl` (`read_only=True, data_only=True`) + `python-docx` + `reportlab`:** Ya incluidos en `requirements.txt`.

## 7. Seguridad, rendimiento y mantenimiento

- **Seguridad:** `sanitize_spreadsheet_text()` neutraliza formula injection (`=`, `+`, `-`, `@`) al exportar `.xlsx`/`.ods`/`.csv`. `_check_zip_limits()` y `_safe_zip_read()` (tope 64 MB por miembro XML) protegen contra Zip Bombs.
- **Rendimiento:** `openpyxl` en modo `read_only=True` evita cargar estilos XML completos en memoria.

## 8. Integracion y pruebas

- Validado con ficheros reales `.xlsx`, `.ods`, `.csv`, `.docx`, `.odt`, `.pptx`, `.rtf`, `.html`, `.txt`: aceptacion de firmas validas, rechazo de `.xlsx` y `.csv` falsificados, extraccion correcta y conversion cruzada a `pdf`, `ods`, `csv`, `docx`, `odt`, `json`, `txt`.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 1.0 | 2026-12-02 | Creacion de `office_loader.py` y ampliacion de `security.py` | Compatibilidad ofimatica y hojas de calculo | Soporte de 21 extensiones nuevas |

## 10. Referencias y trazabilidad

- **Decisiones relacionadas:** [`ADR-002`](ADR-002-migracion-qt6-y-pestana-unificada.md), [`ADR-007`](ADR-007-seguridad-ens-y-servidor-api-rest.md)
- **Modulos relacionados:** [`cargador_ofimatico.md`](../MODULOS/cargador_ofimatico.md), [`seguridad_gobernanza_y_mantenimiento.md`](../MODULOS/seguridad_gobernanza_y_mantenimiento.md)
