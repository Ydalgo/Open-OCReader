"""
Open OCReader - Suite de digitalización y análisis documental 100% offline.
"""

from .engine import OCREngine, OCRBox
from .document_loader import DocumentLoader, PageData
from .converter import DocumentConverter, ConversionResult
from .formats.pdf_builder import build_sandwich_pdf
from .formats.docx_builder import build_docx
from .formats.excel_builder import build_excel
from .formats.txt_builder import build_txt
from .formats.json_builder import build_json

OpenOCReaderGUI = None
try:
    from .gui import OpenOCReaderGUI  # noqa: F401
except ImportError:
    pass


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
