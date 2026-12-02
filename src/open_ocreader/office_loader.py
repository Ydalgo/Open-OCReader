"""
Cargador y conversor nativo de hojas de cálculo y documentos ofimáticos para Open OCReader.
100% offline y sin dependencias externas pesadas obligatorias (usa openpyxl/python-docx
cuando están disponibles y lectores puros Python ZIP+XML para ODF/PPTX/EPUB/RTF/HTML).
"""

from __future__ import annotations

import csv
import html
import io
import json
import re
import shutil
import subprocess
import tempfile
import zipfile
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape as xml_escape

from .security import (
    IMAGE_EXTENSIONS,
    MAX_ARCHIVE_MEMBERS,
    MAX_ARCHIVE_TOTAL_BYTES,
    OFFICE_DOC_EXTENSIONS,
    PDF_EXTENSIONS,
    SPREADSHEET_EXTENSIONS,
    SecurityError,
    TEXT_EXTENSIONS,
    sanitize_spreadsheet_text,
    validate_input_file,
)

MAX_SPREADSHEET_ROWS = 50_000
MAX_SPREADSHEET_COLS = 200
MAX_EMPTY_REPEAT = 50


def classify_file_category(path_or_ext: str | Path) -> str:
    """Clasifica un fichero en 'pdf', 'image', 'spreadsheet', 'office_doc' o 'text'."""
    s = str(path_or_ext).strip().lower()
    ext = s if s.startswith(".") and "/" not in s and "\\" not in s else Path(s).suffix.lower()
    if ext in PDF_EXTENSIONS:
        return "pdf"
    if ext in IMAGE_EXTENSIONS:
        return "image"
    if ext in SPREADSHEET_EXTENSIONS:
        return "spreadsheet"
    if ext in OFFICE_DOC_EXTENSIONS:
        return "office_doc"
    if ext in TEXT_EXTENSIONS:
        return "text"
    return "image"


@dataclass
class OfficeDocument:
    """Representación estructurada unificada de un documento ofimático o hoja de cálculo."""

    file_path: str
    category: str
    title: str
    text: str
    sheets: List[Tuple[str, List[List[str]]]] = field(default_factory=list)
    sections: List[Tuple[str, List[str]]] = field(default_factory=list)
    page_count: int = 1


# ------------------------------------------------------------------ Utilidades texto/XML
def _read_text_auto(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "utf-16", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _safe_zip_read(zf: zipfile.ZipFile, member_name: str, max_bytes: int = 64 * 1024 * 1024) -> bytes:
    info = zf.getinfo(member_name)
    if info.file_size > max_bytes:
        raise SecurityError(f"Elemento '{member_name}' supera el tamaño máximo seguro.")
    return zf.read(info)


def _check_zip_limits(zf: zipfile.ZipFile) -> None:
    members = zf.infolist()
    if len(members) > MAX_ARCHIVE_MEMBERS:
        raise SecurityError("El documento comprimido contiene demasiados elementos internos.")
    if sum(max(0, m.file_size) for m in members) > MAX_ARCHIVE_TOTAL_BYTES:
        raise SecurityError("El documento comprimido supera el tamaño descomprimido máximo permitido.")


def _trim_table(rows: List[List[str]]) -> List[List[str]]:
    """Elimina filas finales vacías y recorta columnas vacías al final de cada fila."""
    cleaned: List[List[str]] = []
    for row in rows:
        r = [str(c).strip() if c is not None else "" for c in row]
        while r and r[-1] == "":
            r.pop()
        if any(r):
            cleaned.append(r)
    return cleaned


def _rows_to_markdown(sheet_name: str, rows: List[List[str]], section_idx: int) -> str:
    """Formatea una hoja tabular como Markdown legible con repetición de cabecera cada 60 filas."""
    if not rows:
        return f"SECCIÓN {section_idx}: Hoja '{sheet_name}' (vacía)"

    max_cols = max(len(r) for r in rows)
    norm_rows = [r + [""] * (max_cols - len(r)) for r in rows]
    headers = [c.replace("|", "\\|").replace("\n", " ") for c in norm_rows[0]]
    header_line = "| " + " | ".join(headers) + " |"
    sep_line = "| " + " | ".join(["---"] * max_cols) + " |"

    lines: List[str] = [f"SECCIÓN {section_idx}: Hoja '{sheet_name}' ({len(norm_rows)} filas, {max_cols} columnas)", ""]
    lines.append(header_line)
    lines.append(sep_line)

    for idx, row in enumerate(norm_rows[1:], start=1):
        if idx > 1 and idx % 60 == 0:
            lines.append("")
            lines.append(f"SECCIÓN {section_idx}.{idx // 60}: Hoja '{sheet_name}' (continuación filas {idx + 1}..)")
            lines.append(header_line)
            lines.append(sep_line)
        cells = [c.replace("|", "\\|").replace("\n", " ") for c in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _format_cell_value(val) -> str:
    if val is None:
        return ""
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return str(val).strip()


# ------------------------------------------------------------------ HTML / XML / RTF helpers
class _SimpleHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._in_table = False
        self._in_row = False
        self._in_cell = False
        self._in_heading = False
        self._buf: List[str] = []
        self._cur_cell: List[str] = []
        self._cur_row: List[str] = []
        self._cur_table: List[List[str]] = []
        self.tables: List[List[List[str]]] = []
        self.sections: List[Tuple[str, List[str]]] = []
        self._cur_sec_title = "Contenido"
        self._cur_sec_paras: List[str] = []

    def _flush_para(self):
        txt = re.sub(r"\s+", " ", "".join(self._buf)).strip()
        self._buf.clear()
        if not txt:
            return
        if self._in_heading:
            if self._cur_sec_paras:
                self.sections.append((self._cur_sec_title, self._cur_sec_paras))
                self._cur_sec_paras = []
            self._cur_sec_title = txt
        else:
            self._cur_sec_paras.append(txt)

    def handle_starttag(self, tag: str, attrs):
        t = tag.lower()
        if t in ("script", "style", "noscript"):
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if t in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._flush_para()
            self._in_heading = True
        elif t in ("p", "div", "li", "br", "blockquote"):
            self._flush_para()
        elif t == "table":
            self._flush_para()
            self._in_table = True
            self._cur_table = []
        elif t == "tr" and self._in_table:
            self._in_row = True
            self._cur_row = []
        elif t in ("td", "th") and self._in_row:
            self._in_cell = True
            self._cur_cell = []

    def handle_endtag(self, tag: str):
        t = tag.lower()
        if t in ("script", "style", "noscript") and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if self._skip_depth:
            return
        if t in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._flush_para()
            self._in_heading = False
        elif t in ("p", "div", "li", "blockquote"):
            self._flush_para()
        elif t in ("td", "th") and self._in_cell:
            self._cur_row.append(re.sub(r"\s+", " ", "".join(self._cur_cell)).strip())
            self._cur_cell.clear()
            self._in_cell = False
        elif t == "tr" and self._in_row:
            if any(self._cur_row):
                self._cur_table.append(self._cur_row)
            self._in_row = False
        elif t == "table" and self._in_table:
            trimmed = _trim_table(self._cur_table)
            if trimmed:
                self.tables.append(trimmed)
            self._in_table = False

    def handle_data(self, data: str):
        if self._skip_depth:
            return
        if self._in_cell:
            self._cur_cell.append(data)
        else:
            self._buf.append(data)

    def close(self):
        super().close()
        self._flush_para()
        if self._cur_sec_paras or not self.sections:
            self.sections.append((self._cur_sec_title, self._cur_sec_paras))


def _decode_rtf(raw_text: str) -> str:
    """Decodificador RTF puro Python que elimina grupos de metadatos y convierte escapes."""
    skip_groups = {
        "fonttbl", "colortbl", "stylesheet", "info", "pict", "object",
        "header", "footer", "headerl", "headerr", "headerf",
        "footerl", "footerr", "footerf", "fldinst", "listtable", "listoverridetable",
    }
    stack: List[Tuple[int, bool]] = []
    ignorable = False
    uc_skip = 1
    out: List[str] = []
    i = 0
    n = len(raw_text)

    while i < n:
        ch = raw_text[i]
        if ch == "{":
            stack.append((uc_skip, ignorable))
            i += 1
        elif ch == "}":
            if stack:
                uc_skip, ignorable = stack.pop()
            i += 1
        elif ch == "\\":
            i += 1
            if i >= n:
                break
            nxt = raw_text[i]
            if nxt in ("\\", "{", "}"):
                if not ignorable:
                    out.append(nxt)
                i += 1
            elif nxt == "*":
                ignorable = True
                i += 1
            elif nxt == "'":
                hex_part = raw_text[i + 1 : i + 3]
                if len(hex_part) == 2:
                    try:
                        b = bytes([int(hex_part, 16)])
                        if not ignorable:
                            out.append(b.decode("cp1252", errors="replace"))
                    except ValueError:
                        pass
                    i += 3
                else:
                    i += 1
            elif nxt in ("\r", "\n"):
                if not ignorable:
                    out.append("\n")
                i += 1
            elif nxt == "~":
                if not ignorable:
                    out.append(" ")
                i += 1
            elif nxt in ("-", "_"):
                if not ignorable and nxt == "_":
                    out.append("-")
                i += 1
            elif nxt.isalpha():
                j = i
                while j < n and raw_text[j].isalpha():
                    j += 1
                word = raw_text[i:j]
                k = j
                if k < n and raw_text[k] == "-":
                    k += 1
                while k < n and raw_text[k].isdigit():
                    k += 1
                param = raw_text[j:k]
                if k < n and raw_text[k] == " ":
                    k += 1
                if word in skip_groups:
                    ignorable = True
                elif word == "uc" and param:
                    try:
                        uc_skip = max(0, int(param))
                    except ValueError:
                        pass
                elif word == "u" and param:
                    try:
                        code = int(param)
                        if code < 0:
                            code += 65536
                        if not ignorable:
                            out.append(chr(code))
                        # Saltar caracteres de respaldo ANSI
                        skipped = 0
                        while skipped < uc_skip and k < n and raw_text[k] not in ("\\", "{", "}"):
                            k += 1
                            skipped += 1
                    except ValueError:
                        pass
                elif not ignorable:
                    if word in ("par", "line"):
                        out.append("\n")
                    elif word == "tab":
                        out.append("\t")
                    elif word in ("emdash", "endash"):
                        out.append("—" if word == "emdash" else "–")
                i = k
            else:
                i += 1
        elif ch in ("\r", "\n"):
            i += 1
        else:
            if not ignorable:
                out.append(ch)
            i += 1

    text = "".join(out)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# ------------------------------------------------------------------ Lectores de Hojas de Cálculo
def _read_xlsx(path: Path) -> OfficeDocument:
    import openpyxl

    wb = openpyxl.load_workbook(str(path), read_only=True, data_only=True)
    sheets: List[Tuple[str, List[List[str]]]] = []
    md_parts: List[str] = []
    try:
        for s_idx, name in enumerate(wb.sheetnames, start=1):
            ws = wb[name]
            raw_rows: List[List[str]] = []
            for r_i, row in enumerate(ws.iter_rows(values_only=True)):
                if r_i >= MAX_SPREADSHEET_ROWS:
                    break
                raw_rows.append([_format_cell_value(v) for v in row[:MAX_SPREADSHEET_COLS]])
            trimmed = _trim_table(raw_rows)
            if trimmed:
                sheets.append((name, trimmed))
                md_parts.append(_rows_to_markdown(name, trimmed, len(sheets)))
    finally:
        wb.close()

    if not sheets:
        sheets.append(("Hoja 1", []))
        md_parts.append("SECCIÓN 1: Hoja vacía (sin datos legibles)")

    return OfficeDocument(
        file_path=str(path),
        category="spreadsheet",
        title=path.stem,
        text="\n\n".join(md_parts),
        sheets=sheets,
        page_count=len(sheets),
    )


def _read_xls(path: Path) -> OfficeDocument:
    head = path.read_bytes()[:512].lstrip(b"\xef\xbb\xbf \t\r\n")
    if head.startswith(b"<"):
        parser = _SimpleHTMLParser()
        parser.feed(_read_text_auto(path))
        parser.close()
        sheets = [(f"Tabla {i}", tbl) for i, tbl in enumerate(parser.tables, start=1)]
        if sheets:
            md_parts = [_rows_to_markdown(name, tbl, idx) for idx, (name, tbl) in enumerate(sheets, start=1)]
            return OfficeDocument(
                file_path=str(path),
                category="spreadsheet",
                title=path.stem,
                text="\n\n".join(md_parts),
                sheets=sheets,
                page_count=len(sheets),
            )

    try:
        import xlrd  # type: ignore

        wb = xlrd.open_workbook(str(path))
        sheets: List[Tuple[str, List[List[str]]]] = []
        md_parts: List[str] = []
        for s_idx in range(wb.nsheets):
            sh = wb.sheet_by_index(s_idx)
            raw_rows: List[List[str]] = []
            for r in range(min(sh.nrows, MAX_SPREADSHEET_ROWS)):
                raw_rows.append([_format_cell_value(sh.cell_value(r, c)) for c in range(min(sh.ncols, MAX_SPREADSHEET_COLS))])
            trimmed = _trim_table(raw_rows)
            if trimmed:
                sheets.append((sh.name, trimmed))
                md_parts.append(_rows_to_markdown(sh.name, trimmed, len(sheets)))
        if not sheets:
            sheets.append(("Hoja 1", []))
            md_parts.append("SECCIÓN 1: Hoja vacía")
        return OfficeDocument(
            file_path=str(path),
            category="spreadsheet",
            title=path.stem,
            text="\n\n".join(md_parts),
            sheets=sheets,
            page_count=len(sheets),
        )
    except ImportError:
        raise RuntimeError(
            "Para leer ficheros binarios antiguos '.xls' instala 'xlrd' o guarda el libro como '.xlsx', '.ods' o '.csv'."
        )


def _read_ods(path: Path) -> OfficeDocument:
    ns_table = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
    ns_text = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
    ns_office = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"

    def _tag(ns: str, local: str) -> str:
        return f"{{{ns}}}{local}"

    with zipfile.ZipFile(str(path), "r") as zf:
        _check_zip_limits(zf)
        xml_bytes = _safe_zip_read(zf, "content.xml")

    root = ET.fromstring(xml_bytes)
    sheets: List[Tuple[str, List[List[str]]]] = []
    md_parts: List[str] = []

    for tbl in root.iter(_tag(ns_table, "table")):
        name = tbl.attrib.get(_tag(ns_table, "name"), f"Hoja {len(sheets) + 1}")
        rows: List[List[str]] = []
        for row_el in tbl.findall(_tag(ns_table, "table-row")):
            if len(rows) >= MAX_SPREADSHEET_ROWS:
                break
            row_repeat = int(row_el.attrib.get(_tag(ns_table, "number-rows-repeated"), "1") or "1")
            cur_row: List[str] = []
            for cell_el in row_el:
                local_name = cell_el.tag.split("}")[-1]
                if local_name not in ("table-cell", "covered-table-cell"):
                    continue
                col_repeat = int(cell_el.attrib.get(_tag(ns_table, "number-columns-repeated"), "1") or "1")
                texts = ["".join(p.itertext()).strip() for p in cell_el.findall(f".//{_tag(ns_text, 'p')}")]
                val_txt = " ".join(t for t in texts if t)
                if not val_txt:
                    val_txt = cell_el.attrib.get(_tag(ns_office, "value"), "")
                cap = min(col_repeat, MAX_EMPTY_REPEAT if not val_txt else MAX_SPREADSHEET_COLS)
                for _ in range(cap):
                    if len(cur_row) >= MAX_SPREADSHEET_COLS:
                        break
                    cur_row.append(val_txt)

            while cur_row and cur_row[-1] == "":
                cur_row.pop()
            if any(cur_row):
                for _ in range(min(row_repeat, 500)):
                    if len(rows) >= MAX_SPREADSHEET_ROWS:
                        break
                    rows.append(list(cur_row))

        trimmed = _trim_table(rows)
        if trimmed:
            sheets.append((name, trimmed))
            md_parts.append(_rows_to_markdown(name, trimmed, len(sheets)))

    if not sheets:
        sheets.append(("Hoja 1", []))
        md_parts.append("SECCIÓN 1: Hoja vacía")

    return OfficeDocument(
        file_path=str(path),
        category="spreadsheet",
        title=path.stem,
        text="\n\n".join(md_parts),
        sheets=sheets,
        page_count=len(sheets),
    )


def _read_csv_tsv(path: Path) -> OfficeDocument:
    content = _read_text_auto(path)
    ext = path.suffix.lower()
    if ext == ".tsv":
        delim = "\t"
    else:
        sample = content[:4096]
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=";,\t|")
            delim = dialect.delimiter
        except csv.Error:
            delim = ";" if sample.count(";") >= sample.count(",") else ","

    reader = csv.reader(io.StringIO(content), delimiter=delim)
    rows: List[List[str]] = []
    for idx, row in enumerate(reader):
        if idx >= MAX_SPREADSHEET_ROWS:
            break
        rows.append([c.strip() for c in row[:MAX_SPREADSHEET_COLS]])

    trimmed = _trim_table(rows)
    sheets = [(path.stem, trimmed)]
    text = _rows_to_markdown(path.stem, trimmed, 1)
    return OfficeDocument(
        file_path=str(path),
        category="spreadsheet",
        title=path.stem,
        text=text,
        sheets=sheets,
        page_count=1,
    )


# ------------------------------------------------------------------ Lectores Ofimáticos y Texto
def _read_docx(path: Path) -> OfficeDocument:
    from docx import Document
    from docx.oxml.table import CT_Tbl
    from docx.oxml.text.paragraph import CT_P
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    doc = Document(str(path))
    sections: List[Tuple[str, List[str]]] = []
    sheets: List[Tuple[str, List[List[str]]]] = []
    cur_title = path.stem
    cur_lines: List[str] = []
    sec_counter = 1

    for child in doc.element.body.iterchildren():
        if isinstance(child, CT_P):
            p = Paragraph(child, doc)
            txt = p.text.strip()
            if not txt:
                continue
            style_name = (p.style.name or "").lower() if p.style else ""
            if "heading" in style_name or "título" in style_name or "title" in style_name:
                if cur_lines:
                    sections.append((cur_title, cur_lines))
                    cur_lines = []
                cur_title = txt
            else:
                cur_lines.append(txt)
        elif isinstance(child, CT_Tbl):
            tbl = Table(child, doc)
            tbl_rows: List[List[str]] = []
            for row in tbl.rows:
                tbl_rows.append([re.sub(r"\s+", " ", cell.text).strip() for cell in row.cells])
            trimmed = _trim_table(tbl_rows)
            if trimmed:
                tname = f"Tabla {len(sheets) + 1}"
                sheets.append((tname, trimmed))
                cur_lines.append(_rows_to_markdown(tname, trimmed, sec_counter))
                sec_counter += 1

    if cur_lines or not sections:
        sections.append((cur_title, cur_lines))

    text_blocks: List[str] = []
    for idx, (stitle, lines) in enumerate(sections, start=1):
        body = "\n".join(lines).strip()
        text_blocks.append(f"SECCIÓN {idx}: {stitle}\n\n{body}" if body else f"SECCIÓN {idx}: {stitle}")

    return OfficeDocument(
        file_path=str(path),
        category="office_doc",
        title=path.stem,
        text="\n\n".join(text_blocks).strip(),
        sheets=sheets,
        sections=sections,
        page_count=max(1, len(sections)),
    )


def _read_odt(path: Path) -> OfficeDocument:
    ns_text = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
    ns_table = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
    ns_office = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"

    with zipfile.ZipFile(str(path), "r") as zf:
        _check_zip_limits(zf)
        xml_bytes = _safe_zip_read(zf, "content.xml")

    root = ET.fromstring(xml_bytes)
    body_text = root.find(f".//{{{ns_office}}}text")
    sections: List[Tuple[str, List[str]]] = []
    sheets: List[Tuple[str, List[List[str]]]] = []
    cur_title = path.stem
    cur_lines: List[str] = []

    if body_text is not None:
        for el in body_text:
            tag = el.tag.split("}")[-1]
            if tag == "h":
                txt = re.sub(r"\s+", " ", "".join(el.itertext())).strip()
                if txt:
                    if cur_lines:
                        sections.append((cur_title, cur_lines))
                        cur_lines = []
                    cur_title = txt
            elif tag == "p":
                txt = re.sub(r"\s+", " ", "".join(el.itertext())).strip()
                if txt:
                    cur_lines.append(txt)
            elif tag == "list":
                for li in el.findall(f".//{{{ns_text}}}p"):
                    txt = re.sub(r"\s+", " ", "".join(li.itertext())).strip()
                    if txt:
                        cur_lines.append(f"• {txt}")
            elif tag == "table":
                t_rows: List[List[str]] = []
                for row_el in el.findall(f"{{{ns_table}}}table-row"):
                    r_vals = []
                    for cell_el in row_el.findall(f"{{{ns_table}}}table-cell"):
                        r_vals.append(re.sub(r"\s+", " ", "".join(cell_el.itertext())).strip())
                    t_rows.append(r_vals)
                trimmed = _trim_table(t_rows)
                if trimmed:
                    tname = f"Tabla {len(sheets) + 1}"
                    sheets.append((tname, trimmed))
                    cur_lines.append(_rows_to_markdown(tname, trimmed, len(sheets)))

    if cur_lines or not sections:
        sections.append((cur_title, cur_lines))

    blocks = [f"SECCIÓN {i}: {t}\n\n" + "\n".join(ls) for i, (t, ls) in enumerate(sections, start=1)]
    return OfficeDocument(
        file_path=str(path),
        category="office_doc",
        title=path.stem,
        text="\n\n".join(blocks).strip(),
        sheets=sheets,
        sections=sections,
        page_count=max(1, len(sections)),
    )


def _read_pptx(path: Path) -> OfficeDocument:
    sections: List[Tuple[str, List[str]]] = []
    sheets: List[Tuple[str, List[List[str]]]] = []

    with zipfile.ZipFile(str(path), "r") as zf:
        _check_zip_limits(zf)
        slide_names = [n for n in zf.namelist() if re.match(r"^ppt/slides/slide\d+\.xml$", n)]
        slide_names.sort(key=lambda s: int(re.search(r"(\d+)\.xml$", s).group(1)))
        for idx, sname in enumerate(slide_names, start=1):
            xml_bytes = _safe_zip_read(zf, sname)
            root = ET.fromstring(xml_bytes)
            lines: List[str] = []
            # Extraer párrafos de texto <a:p>
            ns_a = "http://schemas.openxmlformats.org/drawingml/2006/main"
            for p_el in root.iter(f"{{{ns_a}}}p"):
                txt = "".join(t.text or "" for t in p_el.iter(f"{{{ns_a}}}t")).strip()
                if txt:
                    lines.append(txt)
            # Extraer tablas <a:tbl>
            for tbl_el in root.iter(f"{{{ns_a}}}tbl"):
                t_rows: List[List[str]] = []
                for tr_el in tbl_el.findall(f"{{{ns_a}}}tr"):
                    row_vals = []
                    for tc_el in tr_el.findall(f"{{{ns_a}}}tc"):
                        row_vals.append(" ".join(t.text or "" for t in tc_el.iter(f"{{{ns_a}}}t")).strip())
                    t_rows.append(row_vals)
                trimmed = _trim_table(t_rows)
                if trimmed:
                    sheets.append((f"Diapositiva {idx}", trimmed))
            sections.append((f"Diapositiva {idx}", lines))

    if not sections:
        sections.append((path.stem, []))

    blocks = [f"SECCIÓN {i}: {t}\n\n" + "\n".join(ls) for i, (t, ls) in enumerate(sections, start=1)]
    return OfficeDocument(
        file_path=str(path),
        category="office_doc",
        title=path.stem,
        text="\n\n".join(blocks).strip(),
        sheets=sheets,
        sections=sections,
        page_count=len(sections),
    )


def _read_odp(path: Path) -> OfficeDocument:
    ns_draw = "urn:oasis:names:tc:opendocument:xmlns:drawing:1.0"
    ns_text = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
    with zipfile.ZipFile(str(path), "r") as zf:
        _check_zip_limits(zf)
        xml_bytes = _safe_zip_read(zf, "content.xml")

    root = ET.fromstring(xml_bytes)
    sections: List[Tuple[str, List[str]]] = []
    for idx, page_el in enumerate(root.iter(f"{{{ns_draw}}}page"), start=1):
        lines = [
            re.sub(r"\s+", " ", "".join(p.itertext())).strip()
            for p in page_el.iter(f"{{{ns_text}}}p")
        ]
        lines = [ln for ln in lines if ln]
        sections.append((f"Diapositiva {idx}", lines))

    if not sections:
        sections.append((path.stem, []))
    blocks = [f"SECCIÓN {i}: {t}\n\n" + "\n".join(ls) for i, (t, ls) in enumerate(sections, start=1)]
    return OfficeDocument(
        file_path=str(path),
        category="office_doc",
        title=path.stem,
        text="\n\n".join(blocks).strip(),
        sections=sections,
        page_count=len(sections),
    )


def _read_epub(path: Path) -> OfficeDocument:
    sections: List[Tuple[str, List[str]]] = []
    sheets: List[Tuple[str, List[List[str]]]] = []
    with zipfile.ZipFile(str(path), "r") as zf:
        _check_zip_limits(zf)
        html_files = sorted(
            n for n in zf.namelist() if n.lower().endswith((".xhtml", ".html", ".htm")) and "__MACOSX" not in n
        )
        for idx, hname in enumerate(html_files, start=1):
            raw_html = _safe_zip_read(zf, hname).decode("utf-8", errors="replace")
            parser = _SimpleHTMLParser()
            parser.feed(raw_html)
            parser.close()
            for stitle, paras in parser.sections:
                if paras:
                    title = stitle if stitle != "Contenido" else f"Capítulo {idx}"
                    sections.append((title, paras))
            for tbl in parser.tables:
                sheets.append((f"Tabla {len(sheets) + 1}", tbl))

    if not sections:
        sections.append((path.stem, []))
    blocks = [f"SECCIÓN {i}: {t}\n\n" + "\n".join(ls) for i, (t, ls) in enumerate(sections, start=1)]
    return OfficeDocument(
        file_path=str(path),
        category="office_doc",
        title=path.stem,
        text="\n\n".join(blocks).strip(),
        sheets=sheets,
        sections=sections,
        page_count=max(1, len(sections)),
    )


def _read_legacy_binary_office(path: Path) -> OfficeDocument:
    """Intenta convertir .doc/.ppt con LibreOffice headless si está instalado; si no, informa claramente."""
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    ext = path.suffix.lower()
    target_fmt = "docx" if ext == ".doc" else "pptx"
    if soffice:
        with tempfile.TemporaryDirectory(prefix="ocreader_lo_") as tmpdir:
            proc = subprocess.run(
                [soffice, "--headless", "--convert-to", target_fmt, "--outdir", tmpdir, str(path)],
                capture_output=True,
                text=True,
                timeout=45,
                check=False,
            )
            converted = Path(tmpdir) / f"{path.stem}.{target_fmt}"
            if proc.returncode == 0 and converted.exists():
                doc = _read_docx(converted) if target_fmt == "docx" else _read_pptx(converted)
                doc.file_path = str(path)
                return doc
    raise RuntimeError(
        f"El formato binario heredado '{ext}' requiere LibreOffice instalado o ser guardado previamente como "
        f"'.{target_fmt}' o '.odt'/'.odp'."
    )


def _read_plain_or_markup(path: Path) -> OfficeDocument:
    ext = path.suffix.lower()
    raw_text = _read_text_auto(path)

    if ext in (".html", ".htm"):
        parser = _SimpleHTMLParser()
        parser.feed(raw_text)
        parser.close()
        sheets = [(f"Tabla {i}", tbl) for i, tbl in enumerate(parser.tables, start=1)]
        blocks = [f"SECCIÓN {i}: {t}\n\n" + "\n".join(ls) for i, (t, ls) in enumerate(parser.sections, start=1)]
        for idx, (sname, tbl) in enumerate(sheets, start=1):
            blocks.append(_rows_to_markdown(sname, tbl, len(parser.sections) + idx))
        return OfficeDocument(
            file_path=str(path),
            category="text",
            title=path.stem,
            text="\n\n".join(blocks).strip(),
            sheets=sheets,
            sections=parser.sections,
            page_count=max(1, len(parser.sections)),
        )

    if ext == ".json":
        try:
            parsed = json.loads(raw_text)
            pretty = json.dumps(parsed, ensure_ascii=False, indent=2)
        except Exception:
            pretty = raw_text
        return OfficeDocument(
            file_path=str(path),
            category="text",
            title=path.stem,
            text=pretty,
            sections=[(path.stem, pretty.splitlines())],
            page_count=1,
        )

    if ext == ".xml":
        try:
            root = ET.fromstring(raw_text)
            lines = [re.sub(r"\s+", " ", t).strip() for t in root.itertext() if t and t.strip()]
            clean = "\n".join(lines) or raw_text
        except Exception:
            clean = raw_text
        return OfficeDocument(
            file_path=str(path),
            category="text",
            title=path.stem,
            text=clean,
            sections=[(path.stem, clean.splitlines())],
            page_count=1,
        )

    # .txt, .md, .markdown
    paras = [p.strip() for p in re.split(r"\r?\n", raw_text) if p.strip()]
    return OfficeDocument(
        file_path=str(path),
        category="text",
        title=path.stem,
        text=raw_text.strip(),
        sections=[(path.stem, paras)],
        page_count=max(1, len(raw_text) // 3000 + 1),
    )


def extract_office_content(
    file_path: str,
    progress_cb: Optional[Callable[[str], None]] = None,
) -> OfficeDocument:
    """Punto de entrada único para extraer contenido estructurado de hojas de cálculo y ofimática."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"No se ha encontrado el fichero: {file_path}")
    validate_input_file(path)

    ext = path.suffix.lower()
    if progress_cb:
        progress_cb(f"Leyendo documento ofimático '{path.name}' ({ext})...")

    if ext in (".xlsx", ".xlsm"):
        return _read_xlsx(path)
    if ext == ".xls":
        return _read_xls(path)
    if ext == ".ods":
        return _read_ods(path)
    if ext in (".csv", ".tsv"):
        return _read_csv_tsv(path)
    if ext == ".docx":
        return _read_docx(path)
    if ext == ".odt":
        return _read_odt(path)
    if ext == ".pptx":
        return _read_pptx(path)
    if ext == ".odp":
        return _read_odp(path)
    if ext == ".rtf":
        txt = _decode_rtf(_read_text_auto(path))
        return OfficeDocument(
            file_path=str(path),
            category="office_doc",
            title=path.stem,
            text=txt,
            sections=[(path.stem, [p for p in txt.splitlines() if p.strip()])],
            page_count=max(1, len(txt) // 3000 + 1),
        )
    if ext == ".epub":
        return _read_epub(path)
    if ext in (".doc", ".ppt"):
        return _read_legacy_binary_office(path)
    return _read_plain_or_markup(path)


# ------------------------------------------------------------------ Exportación directa estructurada
def _try_parse_number(text: str):
    if not text:
        return ""
    cleaned = text.replace("€", "").replace("$", "").strip()
    if re.fullmatch(r"-?\d{1,12}", cleaned):
        try:
            return int(cleaned)
        except ValueError:
            return text
    if re.fullmatch(r"-?\d{1,12}[.,]\d{1,6}", cleaned) and cleaned.count(".") + cleaned.count(",") == 1:
        try:
            return float(cleaned.replace(",", "."))
        except ValueError:
            return text
    return text


def _collect_export_sheets(doc: OfficeDocument) -> List[Tuple[str, List[List[str]]]]:
    if doc.sheets:
        return doc.sheets
    rows: List[List[str]] = []
    if doc.sections:
        for title, paras in doc.sections:
            if title:
                rows.append([title])
            for p in paras:
                rows.append([p])
    elif doc.text:
        for ln in doc.text.splitlines():
            if ln.strip():
                rows.append([ln.strip()])
    return [(doc.title or "Datos", rows)]


def _export_office_xlsx(doc: OfficeDocument, output_path: str) -> int:
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()
    if wb.active:
        wb.remove(wb.active)

    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    total_cells = 0

    for idx, (sheet_name, rows) in enumerate(_collect_export_sheets(doc), start=1):
        safe_title = re.sub(r"[\\/*?:\[\]]", "_", sheet_name)[:31] or f"Hoja {idx}"
        ws = wb.create_sheet(title=safe_title)
        for r_i, row in enumerate(rows, start=1):
            for c_i, val in enumerate(row, start=1):
                parsed = _try_parse_number(val)
                cell = ws.cell(row=r_i, column=c_i)
                cell.value = sanitize_spreadsheet_text(parsed) if isinstance(parsed, str) else parsed
                total_cells += 1
                if r_i == 1 and len(rows) > 1:
                    cell.font = header_font
                    cell.fill = header_fill
                    cell.alignment = Alignment(horizontal="center", vertical="center")
        for col in ws.columns:
            max_len = max((len(str(c.value or "")) for c in col), default=8)
            ws.column_dimensions[get_column_letter(col[0].column)].width = min(55, max(max_len + 3, 12))

    wb.save(output_path)
    return total_cells


def _export_office_ods(doc: OfficeDocument, output_path: str) -> int:
    tables_xml: List[str] = []
    total_cells = 0

    for idx, (sheet_name, rows) in enumerate(_collect_export_sheets(doc), start=1):
        num_cols = max((len(r) for r in rows), default=1)
        row_xml: List[str] = []
        for row in rows:
            cells_xml: List[str] = []
            for c_i in range(num_cols):
                raw = row[c_i] if c_i < len(row) else ""
                parsed = _try_parse_number(raw)
                total_cells += 1
                if raw == "":
                    cells_xml.append("<table:table-cell/>")
                elif isinstance(parsed, (int, float)):
                    cells_xml.append(
                        f'<table:table-cell office:value-type="float" office:value="{parsed}">'
                        f'<text:p>{parsed}</text:p></table:table-cell>'
                    )
                else:
                    safe_txt = xml_escape(sanitize_spreadsheet_text(str(parsed)))
                    cells_xml.append(
                        f'<table:table-cell office:value-type="string"><text:p>{safe_txt}</text:p></table:table-cell>'
                    )
            row_xml.append(f'<table:table-row>{"".join(cells_xml)}</table:table-row>')
        if not row_xml:
            row_xml.append("<table:table-row><table:table-cell/></table:table-row>")
        tables_xml.append(
            f'<table:table table:name="{xml_escape(sheet_name or f"Hoja {idx}")}">'
            f'<table:table-column table:number-columns-repeated="{num_cols}"/>'
            f'{"".join(row_xml)}</table:table>'
        )

    content_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<office:document-content
    xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
    xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"
    xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
    office:version="1.2">
  <office:body><office:spreadsheet>{"".join(tables_xml)}</office:spreadsheet></office:body>
</office:document-content>"""
    manifest_xml = """<?xml version="1.0" encoding="UTF-8"?>
<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2">
  <manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.spreadsheet"/>
  <manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>
</manifest:manifest>"""
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("mimetype", "application/vnd.oasis.opendocument.spreadsheet", compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/manifest.xml", manifest_xml.encode("utf-8"))
        zf.writestr("content.xml", content_xml.encode("utf-8"))
    return total_cells


def _export_office_csv(doc: OfficeDocument, output_path: str) -> int:
    total = 0
    sheets = _collect_export_sheets(doc)
    with open(output_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        for idx, (name, rows) in enumerate(sheets, start=1):
            if len(sheets) > 1:
                if idx > 1:
                    writer.writerow([])
                writer.writerow([f"--- {name} ---"])
            for row in rows:
                writer.writerow([sanitize_spreadsheet_text(c) for c in row])
                total += len(row)
    return total


def _export_office_docx(doc: OfficeDocument, output_path: str) -> int:
    from docx import Document

    out = Document()
    out.add_heading(doc.title or "Documento", level=1)
    elements = 0

    for sec_title, paras in doc.sections:
        if sec_title and sec_title != doc.title:
            out.add_heading(sec_title, level=2)
        for p in paras:
            if p.strip():
                out.add_paragraph(p)
                elements += 1

    for sname, rows in doc.sheets:
        if not rows:
            continue
        out.add_heading(sname, level=2)
        max_c = max(len(r) for r in rows)
        tbl = out.add_table(rows=len(rows), cols=max_c)
        tbl.style = "Table Grid"
        for r_i, row in enumerate(rows):
            for c_i in range(max_c):
                val = row[c_i] if c_i < len(row) else ""
                tbl.cell(r_i, c_i).text = val
                elements += 1

    out.save(output_path)
    return max(elements, 1)


def _export_office_odt(doc: OfficeDocument, output_path: str) -> int:
    body_parts: List[str] = [f'<text:h text:outline-level="1">{xml_escape(doc.title or "Documento")}</text:h>']
    elements = 0

    for sec_title, paras in doc.sections:
        if sec_title and sec_title != doc.title:
            body_parts.append(f'<text:h text:outline-level="2">{xml_escape(sec_title)}</text:h>')
        for p in paras:
            if p.strip():
                body_parts.append(f"<text:p>{xml_escape(p)}</text:p>")
                elements += 1

    for sname, rows in doc.sheets:
        if not rows:
            continue
        body_parts.append(f'<text:h text:outline-level="2">{xml_escape(sname)}</text:h>')
        num_cols = max(len(r) for r in rows)
        row_xml: List[str] = []
        for row in rows:
            c_xml = []
            for c_i in range(num_cols):
                val = row[c_i] if c_i < len(row) else ""
                c_xml.append(f'<table:table-cell office:value-type="string"><text:p>{xml_escape(val)}</text:p></table:table-cell>')
                elements += 1
            row_xml.append(f'<table:table-row>{"".join(c_xml)}</table:table-row>')
        body_parts.append(
            f'<table:table table:name="{xml_escape(sname)}">'
            f'<table:table-column table:number-columns-repeated="{num_cols}"/>'
            f'{"".join(row_xml)}</table:table>'
        )

    content_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<office:document-content
    xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
    xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
    xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"
    office:version="1.2">
  <office:body><office:text>{"".join(body_parts)}</office:text></office:body>
</office:document-content>"""
    manifest_xml = """<?xml version="1.0" encoding="UTF-8"?>
<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2">
  <manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/>
  <manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>
</manifest:manifest>"""
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("mimetype", "application/vnd.oasis.opendocument.text", compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/manifest.xml", manifest_xml.encode("utf-8"))
        zf.writestr("content.xml", content_xml.encode("utf-8"))
    return max(elements, 1)


def _register_unicode_pdf_font() -> str:
    """Registra una fuente TTF Unicode del sistema si existe para evitar cuadros negros en PDF."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    candidates = [
        ("OCReaderUnicode", Path("C:/Windows/Fonts/arial.ttf")),
        ("OCReaderUnicode", Path("C:/Windows/Fonts/segoeui.ttf")),
        ("OCReaderUnicode", Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")),
        ("OCReaderUnicode", Path("/System/Library/Fonts/Supplemental/Arial.ttf")),
    ]
    for font_name, font_path in candidates:
        if font_path.exists():
            try:
                if font_name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(font_name, str(font_path)))
                return font_name
            except Exception:
                continue
    return "Helvetica"


def _export_office_pdf(doc: OfficeDocument, output_path: str, pdfa: bool = False) -> int:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    max_cols = max((max((len(r) for r in rows), default=1) for _n, rows in doc.sheets), default=1)
    page_size = landscape(A4) if max_cols > 6 else A4
    font_name = _register_unicode_pdf_font()

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("OCTitle", parent=styles["Heading1"], fontName=font_name, fontSize=14, spaceAfter=10)
    h2_style = ParagraphStyle("OCH2", parent=styles["Heading2"], fontName=font_name, fontSize=11, spaceBefore=8, spaceAfter=6)
    body_style = ParagraphStyle("OCBody", parent=styles["Normal"], fontName=font_name, fontSize=9.5, leading=13)
    cell_style = ParagraphStyle("OCCell", parent=styles["Normal"], fontName=font_name, fontSize=8, leading=10)

    story = [Paragraph(html.escape(doc.title or "Documento"), title_style), Spacer(1, 4)]
    elements = 0

    for sec_title, paras in doc.sections:
        if sec_title and sec_title != doc.title:
            story.append(Paragraph(html.escape(sec_title), h2_style))
        for p in paras:
            if p.strip():
                story.append(Paragraph(html.escape(p), body_style))
                story.append(Spacer(1, 3))
                elements += 1

    avail_w = page_size[0] - 56
    for sname, rows in doc.sheets:
        if not rows:
            continue
        story.append(Paragraph(html.escape(sname), h2_style))
        cols = max(len(r) for r in rows)
        col_w = avail_w / max(cols, 1)
        table_data = []
        for r in rows:
            padded = r + [""] * (cols - len(r))
            table_data.append([Paragraph(html.escape(c), cell_style) for c in padded])
            elements += cols

        tbl = Table(table_data, colWidths=[col_w] * cols, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        story.append(tbl)
        story.append(Spacer(1, 10))

    pdf_doc = SimpleDocTemplate(output_path, pagesize=page_size, leftMargin=28, rightMargin=28, topMargin=28, bottomMargin=28)
    pdf_doc.build(story)

    if pdfa:
        from .formats.pdf_builder import _apply_pdfa_metadata_and_profile
        _apply_pdfa_metadata_and_profile(output_path, grayscale=False)

    return max(elements, 1)


def _export_office_epub(doc: OfficeDocument, output_path: str) -> int:
    body_html = [f"<h1>{html.escape(doc.title or 'Documento')}</h1>"]
    elements = 0
    for sec_title, paras in doc.sections:
        if sec_title and sec_title != doc.title:
            body_html.append(f"<h2>{html.escape(sec_title)}</h2>")
        for p in paras:
            if p.strip():
                body_html.append(f"<p>{html.escape(p)}</p>")
                elements += 1
    for sname, rows in doc.sheets:
        if not rows:
            continue
        body_html.append(f"<h2>{html.escape(sname)}</h2><table>")
        for r_i, row in enumerate(rows):
            tag = "th" if r_i == 0 else "td"
            cells = "".join(f"<{tag}>{html.escape(c)}</{tag}>" for c in row)
            body_html.append(f"<tr>{cells}</tr>")
            elements += len(row)
        body_html.append("</table>")

    xhtml = f"""<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><head><title>{html.escape(doc.title)}</title>
<style>table{{border-collapse:collapse;width:100%}}th,td{{border:1px solid #999;padding:4px}}</style>
</head><body>{"".join(body_html)}</body></html>"""
    container_xml = """<?xml version="1.0"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""
    opf_xml = f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="BookId">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{html.escape(doc.title)}</dc:title><dc:language>es</dc:language></metadata>
  <manifest><item id="chap1" href="chap1.xhtml" media-type="application/xhtml+xml"/></manifest>
  <spine><itemref idref="chap1"/></spine>
</package>"""
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/container.xml", container_xml.encode("utf-8"))
        zf.writestr("OEBPS/content.opf", opf_xml.encode("utf-8"))
        zf.writestr("OEBPS/chap1.xhtml", xhtml.encode("utf-8"))
    return max(elements, 1)


def convert_office_document(
    doc: OfficeDocument,
    output_path: str,
    output_format: str,
    pdfa: bool = False,
) -> Tuple[int, int]:
    """
    Convierte un OfficeDocument al formato de salida solicitado.
    Devuelve (total_pages, total_elements).
    """
    fmt = output_format.lower().lstrip(".")
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    if fmt == "xlsx":
        elems = _export_office_xlsx(doc, output_path)
    elif fmt == "ods":
        elems = _export_office_ods(doc, output_path)
    elif fmt == "csv":
        elems = _export_office_csv(doc, output_path)
    elif fmt == "docx":
        elems = _export_office_docx(doc, output_path)
    elif fmt == "odt":
        elems = _export_office_odt(doc, output_path)
    elif fmt in ("pdf", "pdfa"):
        elems = _export_office_pdf(doc, output_path, pdfa=(pdfa or fmt == "pdfa"))
    elif fmt == "epub":
        elems = _export_office_epub(doc, output_path)
    elif fmt == "txt":
        Path(output_path).write_text(doc.text, encoding="utf-8")
        elems = len(doc.text.splitlines())
    elif fmt == "json":
        payload = {
            "source": Path(doc.file_path).name,
            "category": doc.category,
            "title": doc.title,
            "sheets": [{"name": n, "rows": r} for n, r in doc.sheets],
            "sections": [{"title": t, "paragraphs": p} for t, p in doc.sections],
            "text": doc.text,
        }
        Path(output_path).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        elems = len(doc.sheets) + len(doc.sections)
    else:
        raise ValueError(f"Formato de salida '{fmt}' no soportado para conversión ofimática.")

    return max(1, doc.page_count), max(1, elems)
