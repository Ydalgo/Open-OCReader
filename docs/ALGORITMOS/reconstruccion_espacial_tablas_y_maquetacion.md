# Algoritmo: Reconstruccion Espacial de Tablas, Deteccion Sandwich y Limpieza de Marcas

## 1. Identificacion del componente

- **Nombre:** Heuristicas Geometricas de Maquetacion y Procesamiento Visual PDF
- **Identificador:** `ALG-SPATIAL-PDF`
- **Version:** `1.0`
- **Fecha de creacion:** `2026-11-19`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/formats/excel_builder.py`, `src/open_ocreader/formats/ods_builder.py`, `src/open_ocreader/formats/csv_builder.py`, `src/open_ocreader/converter.py`, `src/open_ocreader/document_loader.py`, `src/open_ocreader/pdf_tools.py`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

1. Al exportar OCR de facturas o formularios a Excel/ODS/CSV, es necesario agrupar cajas `OCRBox` sueltas en filas y columnas coherentes.
2. En PDFs que ya tienen texto, hay que distinguir un PDF nativo vectorial de un PDF *sandwich* (imagen a pagina completa + texto invisible) para no romper su aspecto visual al convertir a DOCX.
3. En escaneos con marcas de agua claras o coloreadas, se necesita limpiar el fondo conservando el texto oscuro.

## 3. Analisis de alternativas y decisiones

Se implementaron heuristicas geometricas deterministas ligeras en Python + OpenCV en lugar de modelos pesados de deteccion de tablas.

## 4. Funcionamiento interno

1. **Agrupacion espacial en filas y columnas (`excel_builder.py`, reutilizada por `ods_builder.py` y `csv_builder.py`):**
   - `_group_into_rows(boxes)`: ordena por `center_y` y agrupa en la misma fila si `abs(box.center_y - ref.center_y) <= max(ref.height, box.height) * 0.6`; luego ordena cada fila por `min_x`.
   - `_detect_column_centers(boxes)`: agrupa posiciones `min_x` ordenadas con tolerancia horizontal `h_tol = 45.0` px y calcula el centroide de cada cluster.
2. **Deteccion de texto nativo (`document_loader.py`):**
   - `_has_meaningful_text()`: `sum(c.isalnum()) >= MIN_EMBEDDED_TEXT_CHARS (15)`.
3. **Deteccion de PDF basado en imagen (`converter.py`):**
   - `_pdf_is_image_based(pdf_path, min_coverage=0.6)`: cuenta paginas donde alguna imagen cubre `>= 60 %` del area; devuelve `True` si `image_pages * 2 > total`.
4. **Limpieza de marcas de agua en escaneos (`pdf_tools.py`):**
   - `_clean_scan_watermark_image()`: reemplaza por blanco `[255, 255, 255]` los pixeles donde `(gray > 175) | ((hsv[:, :, 1] > 35) & (hsv[:, :, 2] > 130))`.

## 5. Algoritmos y logica de decision

- **Ejemplo practico:** Dos cajas OCR en `y=120` (altura 20) y `y=128` (altura 18) cumplen `|128-120| = 8 <= 20*0.6 = 12`, por lo que quedan en la misma fila; si sus `min_x` son `50` y `220`, forman dos columnas distintas (`|220-50| > 45.0`).
- **Limitaciones conocidas:** Tablas con celdas muy juntas (< 45 px entre columnas) pueden fusionarse en una columna; la limpieza OpenCV en escaneos puede atenuar texto muy claro o sellos de color palido.

## 6. Eleccion tecnologica

- `numpy`, `opencv-python` (`cv2.cvtColor`), `PyMuPDF`, `openpyxl`.

## 7. Seguridad, rendimiento y mantenimiento

- `sanitize_spreadsheet_text()` aplicado en cada celda generada; `MAX_PDF_PAGES = 300` en `pdf_tools.py`.

## 8. Integracion y pruebas

- Compartido entre `excel_builder.py`, `ods_builder.py` y `csv_builder.py` sin duplicar logica.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 1.0 | 2026-11-19 | Clustering filas/columnas, sandwich y limpieza OpenCV | Fidelidad tabular y PDF | Exportacion limpia |

## 10. Referencias y trazabilidad

- **Modulos:** [`nucleo_ocr_y_conversion.md`](../MODULOS/nucleo_ocr_y_conversion.md)
