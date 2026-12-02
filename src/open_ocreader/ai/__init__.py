"""
Módulo de Inteligencia Artificial Local (Fase 2) para Open OCReader.
Incluye gestión portable de llama.cpp, OCR de manuscritos con Qwen3-VL,
traducción contextual al español, preguntas al documento y anonimización.
"""

import importlib

_LAZY_AI_EXPORTS = {
    "LlamaRuntimeManager": (".runtime_manager", "LlamaRuntimeManager"),
    "DocumentAnonymizer": (".anonymizer", "DocumentAnonymizer"),
    "DocumentTranslator": (".translator", "DocumentTranslator"),
    "DocumentQA": (".document_qa", "DocumentQA"),
    "HandwritingOCREngine": (".handwriting_ocr", "HandwritingOCREngine"),
    "AIDetector": (".ai_detector", "AIDetector"),
    "AIDetectionReport": (".ai_detector", "AIDetectionReport"),
    "SegmentAnalysis": (".ai_detector", "SegmentAnalysis"),
    "OnnxAITextClassifier": (".ai_detector", "OnnxAITextClassifier"),
    "export_ai_detection_report": (".ai_detector", "export_ai_detection_report"),
}


def __getattr__(name: str):
    """Carga diferida (PEP 562) para no cargar requests/huggingface_hub si solo se consulta hardware."""
    target = _LAZY_AI_EXPORTS.get(name)
    if target is not None:
        mod_path, attr = target
        mod = importlib.import_module(mod_path, __name__)
        val = getattr(mod, attr)
        globals()[name] = val
        return val
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = [
    "LlamaRuntimeManager",
    "DocumentAnonymizer",
    "DocumentTranslator",
    "DocumentQA",
    "HandwritingOCREngine",
    "AIDetector",
    "AIDetectionReport",
    "SegmentAnalysis",
    "OnnxAITextClassifier",
    "export_ai_detection_report",
]
