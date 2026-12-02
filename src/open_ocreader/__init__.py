"""
Open OCReader - Suite de digitalización y análisis documental 100% offline.
"""

import importlib

_LAZY_EXPORTS = {
    "OCREngine": (".engine", "OCREngine"),
    "OCRBox": (".engine", "OCRBox"),
    "DocumentLoader": (".document_loader", "DocumentLoader"),
    "PageData": (".document_loader", "PageData"),
    "DocumentConverter": (".converter", "DocumentConverter"),
    "ConversionResult": (".converter", "ConversionResult"),
    "build_sandwich_pdf": (".formats.pdf_builder", "build_sandwich_pdf"),
    "build_docx": (".formats.docx_builder", "build_docx"),
    "build_excel": (".formats.excel_builder", "build_excel"),
    "build_txt": (".formats.txt_builder", "build_txt"),
    "build_json": (".formats.json_builder", "build_json"),
}


def __getattr__(name: str):
    """Carga diferida (PEP 562) para evitar importar todo el stack OCR/PDF al arrancar la GUI."""
    if name == "OpenOCReaderGUI":
        try:
            mod = importlib.import_module(".gui", __name__)
            val = getattr(mod, "OpenOCReaderGUI", None)
        except ImportError:
            val = None
        globals()[name] = val
        return val
    target = _LAZY_EXPORTS.get(name)
    if target is not None:
        mod_path, attr = target
        mod = importlib.import_module(mod_path, __name__)
        val = getattr(mod, attr)
        globals()[name] = val
        return val
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def launch_gui(engine: str = "auto", *args, **kwargs):
    """Inicia la interfaz gráfica priorizando PySide6 (Qt 6) con respaldo Tkinter."""
    selected = (engine or "auto").lower()
    if selected in ("auto", "qt"):
        try:
            from .gui_qt import launch_gui_qt
            return launch_gui_qt()
        except ImportError:
            if selected == "qt":
                raise RuntimeError("PySide6 no está instalado para iniciar el motor Qt.")

    try:
        from .gui import launch_gui as _launch_tk_gui
        return _launch_tk_gui(engine=selected, *args, **kwargs)
    except ImportError as exc:
        raise RuntimeError(
            "Ningún motor GUI disponible (instala PySide6 o python3-tk para usar la interfaz gráfica)."
        ) from exc

__version__ = "0.3.2"
__all__ = [
    "OCREngine",
    "OCRBox",
    "DocumentLoader",
    "PageData",
    "DocumentConverter",
    "ConversionResult",
    "build_sandwich_pdf",
    "build_docx",
    "build_excel",
    "build_txt",
    "build_json",
    "launch_gui",
    "OpenOCReaderGUI",
]
