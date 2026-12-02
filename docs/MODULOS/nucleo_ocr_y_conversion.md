# Modulo: Nucleo OCR, Conversion y Herramientas PDF

## 1. Identificacion del componente

- **Nombre:** Nucleo OCR, Orquestador de Conversion y Herramientas PDF
- **Identificador:** `MOD-OCR-CONV`
- **Version:** `0.3.2`
- **Fecha de creacion:** `2026-11-19`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/engine.py`, `src/open_ocreader/document_loader.py`, `src/open_ocreader/converter.py`, `src/open_ocreader/pdf_tools.py`, `src/open_ocreader/formats/`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

**¿Que problema queremos resolver?**
Convertir imagenes y PDFs (nativos, hibridos o escaneados) en documentos editables, buscables o de archivo publico (PDF/A-2b) conservando fidelidad visual, y ofrecer manipulacion directa de PDFs (desbloqueo, eliminacion de firmas `/Sig`, limpieza de marcas de agua y compresion).

**Objetivo principal:**
Proveer una tuberia determinista rapida que omita OCR en paginas con texto embebido y exporte a 10 formatos (`pdf`, `pdfa`, `docx`, `odt`, `xlsx`, `ods`, `csv`, `epub`, `txt`, `json`).

## 3. Analisis de alternativas y decisiones

Se eligio `RapidOCR` (`rapidocr-onnxruntime`) frente a Tesseract por su precision en tablas y ejecucion ligera en CPU, combinado con `PyMuPDF` + `pypdfium2` + `pikepdf` + `pdf2docx` + `reportlab`. Ver [`ADR-001`](../DECISIONES/ADR-001-arquitectura-offline-ocr-e-ia-local.md) y [`ADR-004`](../DECISIONES/ADR-004-soporte-universal-ofimatica-y-hojas-calculo.md).

## 4. Funcionamiento interno

- **`engine.py`:** `OCREngine.get_instance()` inicializa `RapidOCR()` como singleton; `process_image(image)` devuelve `List[OCRBox]` con poligonos, texto y confianza.
- **`document_loader.py`:** `DocumentLoader.inspect_pdf_text()` extrae texto por pagina sin rasterizar; `extract_text_smart()` delega ofimatica/texto en `office_loader.py` y en PDFs ejecuta OCR solo en paginas sin texto (`alnum < MIN_EMBEDDED_TEXT_CHARS = 15`).
- **`converter.py`:** `DocumentConverter.convert()` atiende documentos ofimaticos via `office_loader.py`, PDFs nativos -> DOCX via `pdf2docx` (salvo PDFs imagen/sandwich detectados por `_pdf_is_image_based()`), y el resto pagina a pagina hacia `formats/*`. `translate_document()` aplica traduccion contextual con preservacion visual e *inpainting*.
- **`pdf_tools.py`:** `unlock_pdf()`, `remove_signatures()`, `remove_watermarks()` y `optimize_pdf()`, todos con `validate_input_file()` y limite `MAX_PDF_PAGES = 300`.
- **`formats/`:** `pdf_builder.py`, `docx_builder.py`, `odt_builder.py`, `excel_builder.py`, `ods_builder.py`, `csv_builder.py`, `epub_builder.py`, `txt_builder.py`, `json_builder.py`, `conversation_exporter.py`.

## 5. Algoritmos y logica de decision

Ver [`reconstruccion_espacial_tablas_y_maquetacion.md`](../ALGORITMOS/reconstruccion_espacial_tablas_y_maquetacion.md) (agrupacion por filas `v_tol`, clustering columnas `h_tol = 45.0`, deteccion sandwich y limpieza de marcas de agua OpenCV).

## 6. Eleccion tecnologica

- `rapidocr-onnxruntime`, `PyMuPDF`, `pypdfium2`, `pikepdf`, `pdf2docx`, `reportlab`, `python-docx`, `openpyxl`, `opencv-python`, `Pillow`.

## 7. Seguridad, rendimiento y mantenimiento

- **Seguridad:** `Image.MAX_IMAGE_PIXELS = 80_000_000` contra bombas de descompresion; `MAX_PDF_PAGES = 300`; `sanitize_spreadsheet_text()` en `excel_builder.py`, `ods_builder.py` y `csv_builder.py`.
- **Rendimiento:** Singleton en `OCREngine`; `inspect_pdf_text()` evita rasterizacion cuando el PDF ya es buscable.

## 8. Integracion y pruebas

- Consumido por `gui_qt.py`, `gui.py`, `ocr_tool.py` y `server/api.py`. Validado convirtiendo `.pdf`, `.xlsx` y `.docx` a multiples formatos.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 0.1.0 | 2026-11-19 | `OCREngine`, `DocumentLoader`, `DocumentConverter` | Base OCR | PDF/DOCX/XLSX/TXT/JSON |
| 0.3.0 | 2026-11-19 | `pdf_tools.py`, PDF/A-2b, ODT, ODS, CSV, EPUB | Adm. Publicas | 10 formatos y herramientas PDF |
| 0.3.2 | 2026-12-02 | Integracion con `office_loader.py` | Soporte ofimatico | Conversion directa sin OCR |

## 10. Referencias y trazabilidad

- **ADRs:** [`ADR-001`](../DECISIONES/ADR-001-arquitectura-offline-ocr-e-ia-local.md), [`ADR-004`](../DECISIONES/ADR-004-soporte-universal-ofimatica-y-hojas-calculo.md)
- **Algoritmos:** [`reconstruccion_espacial_tablas_y_maquetacion.md`](../ALGORITMOS/reconstruccion_espacial_tablas_y_maquetacion.md)
