"""
Detector de generación por IA 100% local (Opción D):
  - Nivel 1 (siempre disponible, 0 MB): Estilometría + estadística forense por bloque
    (burstiness, diversidad léxica MATTR, repetición n-gramas, marcadores LLM ES/EN,
    caracteres Unicode invisibles, metadatos PDF/DOCX y contraste de autoría mixta).
  - Nivel 2 (Opción B de serie con Qwen3-VL, 0 MB extra): Perplejidad por token (logprobs)
    vía llama-server + varianza local (con respaldo estructurado Qwen3-VL).
  - Nivel 3 (Opción D opcional, bajo demanda): Clasificador neuronal ONNX en CPU
    (onnxruntime + tokenizers) en models/ai_detector_onnx/.
  - Imágenes (0 MB extra): Metadatos C2PA/EXIF/XMP/PNG chunks + análisis forense ELA/ruido
    OpenCV/NumPy + revisión visual opcional con Qwen3-VL.
"""

from __future__ import annotations

import html as _html
import io
import json
import math
import re
import statistics
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from ..logger import get_logger
from ..office_loader import classify_file_category
from ..paths import resolve_asset_dir
from ..security import validate_input_file

logger = get_logger("ai.detector")

AI_DETECTOR_DISCLAIMER = (
    "Aviso de transparencia (EU AI Act / Supervisión humana): ningún detector de contenido generado por IA es 100% infalible. "
    "Estos porcentajes y señales son indicadores estadísticos orientativos sujetos siempre a validación humana, "
    "nunca una prueba concluyente por sí sola."
)

DEFAULT_ONNX_REPO = "mujian2026/multilingual-ai-text-detector"

_INVISIBLE_CHARS = {
    "\u200b": "ZWSP",
    "\u200c": "ZWNJ",
    "\u200d": "ZWJ",
    "\u202f": "NNBSP",
    "\u00ad": "SHY",
    "\ufeff": "BOM",
}

_LLM_PHRASES_ES = (
    "cabe destacar",
    "es importante destacar",
    "en el panorama actual",
    "en conclusión",
    "en definitiva",
    "desempeña un papel crucial",
    "juega un papel fundamental",
    "es fundamental señalar",
    "sin lugar a dudas",
    "hoy en día",
    "a lo largo de la historia",
    "en última instancia",
    "resulta imprescindible",
    "no cabe duda de que",
    "por otro lado",
    "en resumen",
    "en este sentido",
    "como resultado",
    "de manera significativa",
    "abordar este desafío",
    "en un mundo cada vez más",
)

_LLM_PHRASES_EN = (
    "delve into",
    "in today's fast-paced world",
    "in conclusion",
    "plays a crucial role",
    "it is worth noting",
    "moreover",
    "furthermore",
    "tapestry",
    "testament to",
    "landscape of",
    "underscores the importance",
    "pivotal role",
    "multifaceted",
    "comprehensive overview",
    "in summary",
    "ultimately",
)

_RE_SENT_SPLIT = re.compile(r"(?<=[.!?…])\s+(?=[A-ZÁÉÍÓÚÑÜ\"“'¿¡\d])")
_RE_WORD = re.compile(r"[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ0-9]+")
_RE_MD_BOLD_LIST = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+\*\*[^*]{2,50}:\*\*", re.MULTILINE)


@dataclass
class SegmentAnalysis:
    """Resultado detallado por bloque/párrafo (o capa de evidencia en imágenes)."""

    index: int
    text: str
    char_count: int
    word_count: int
    ai_probability: float
    verdict: str  # 'ai_high' | 'mixed' | 'human_likely'
    stylometry_score: float
    perplexity: Optional[float] = None
    perplexity_score: Optional[float] = None
    onnx_score: Optional[float] = None
    reasons: List[str] = field(default_factory=list)


@dataclass
class AIDetectionReport:
    """Informe completo de detección de generación por IA."""

    file_path: str
    file_name: str
    file_kind: str  # 'document' | 'image'
    ai_percentage: float
    human_percentage: float
    confidence_label: str
    engines_used: List[str]
    segments: List[SegmentAnalysis]
    summary_notes: List[str] = field(default_factory=list)
    metadata_findings: List[str] = field(default_factory=list)
    disclaimer: str = AI_DETECTOR_DISCLAIMER
    elapsed_seconds: float = 0.0
    timestamp: str = ""


def _clamp_pct(val: float) -> float:
    return round(max(0.0, min(100.0, float(val))), 1)


def _sigmoid(x: float) -> float:
    x_c = max(-30.0, min(30.0, x))
    return 1.0 / (1.0 + math.exp(-x_c))


def _verdict_for_prob(prob: float) -> str:
    if prob >= 65.0:
        return "ai_high"
    if prob >= 40.0:
        return "mixed"
    return "human_likely"


# ------------------------------------------------------------------ Segmentación de texto
def _segment_text_for_detection(text: str) -> List[str]:
    """Divide el texto en bloques coherentes de ~40-200 palabras sin cortar frases."""
    raw_blocks = [b.strip() for b in re.split(r"\n{2,}", text or "") if b.strip()]
    if not raw_blocks:
        return []

    # Fusionar encabezados o bloques muy cortos (< 18 palabras) con el siguiente bloque
    merged: List[str] = []
    carry = ""
    for blk in raw_blocks:
        combined = f"{carry}\n\n{blk}".strip() if carry else blk
        wc = len(_RE_WORD.findall(combined))
        if wc < 18:
            carry = combined
        else:
            merged.append(combined)
            carry = ""
    if carry:
        if merged:
            merged[-1] = f"{merged[-1]}\n\n{carry}".strip()
        else:
            merged.append(carry)

    # Trocear bloques muy largos (> 240 palabras) por límites de frase
    final_segments: List[str] = []
    for blk in merged:
        words = _RE_WORD.findall(blk)
        if len(words) <= 240:
            final_segments.append(blk)
            continue
        sentences = [s.strip() for s in _RE_SENT_SPLIT.split(blk) if s.strip()]
        if len(sentences) <= 1:
            final_segments.append(blk)
            continue
        buf: List[str] = []
        buf_words = 0
        for sent in sentences:
            sw = len(_RE_WORD.findall(sent))
            if buf and buf_words + sw > 175:
                final_segments.append(" ".join(buf))
                buf = [sent]
                buf_words = sw
            else:
                buf.append(sent)
                buf_words += sw
        if buf:
            final_segments.append(" ".join(buf))

    return final_segments


# ------------------------------------------------------------------ Nivel 1: Estilometría + Forense
def _detect_invisible_unicode(text: str) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for ch, name in _INVISIBLE_CHARS.items():
        c = text.count(ch)
        if c > 0:
            counts[name] = c
    return counts


def _is_tabular_or_numeric(text: str, words: List[str]) -> bool:
    if not words:
        return False
    num_tokens = sum(1 for w in words if w.isdigit())
    pipe_lines = sum(1 for ln in text.splitlines() if ln.strip().startswith("|"))
    total_lines = max(1, len(text.splitlines()))
    return (num_tokens / len(words)) > 0.45 or (pipe_lines / total_lines) > 0.55


def _analyze_segment_stylometry(seg_text: str) -> Tuple[float, List[str], Dict[str, float]]:
    """
    Calcula un índice estilométrico 0..100 y devuelve (score, motivos, métricas_crudas).
    """
    words = [w.lower() for w in _RE_WORD.findall(seg_text)]
    n_words = len(words)
    reasons: List[str] = []

    if n_words < 12:
        return 35.0, ["Bloque demasiado corto para evaluación estilométrica fiable."], {"burstiness": 0.5, "mattr": 0.7}

    if _is_tabular_or_numeric(seg_text, words):
        return 25.0, ["Contenido tabular o numérico (no es prosa continua evaluable)."], {"burstiness": 0.5, "mattr": 0.7}

    # 1. Burstiness (variación de longitud de frases)
    sentences = [s.strip() for s in _RE_SENT_SPLIT.split(seg_text) if len(_RE_WORD.findall(s)) >= 3]
    sent_lens = [len(_RE_WORD.findall(s)) for s in sentences]
    if len(sent_lens) >= 3:
        mean_len = statistics.mean(sent_lens)
        std_len = statistics.pstdev(sent_lens)
        burstiness = std_len / max(mean_len, 1.0)
    else:
        mean_len = float(n_words)
        burstiness = 0.42

    # 2. Diversidad léxica MATTR (ventana de 40 palabras)
    win = min(40, n_words)
    if n_words <= win:
        mattr = len(set(words)) / max(1, n_words)
    else:
        ttrs = [len(set(words[i : i + win])) / win for i in range(0, n_words - win + 1, 5)]
        mattr = statistics.mean(ttrs) if ttrs else (len(set(words)) / n_words)

    # 3. Repetición de trigramas
    trigrams = [tuple(words[i : i + 3]) for i in range(max(0, n_words - 2))]
    tri_counts = Counter(trigrams)
    repeated_tri = sum(c - 1 for c in tri_counts.values() if c > 1)
    tri_rep_ratio = repeated_tri / max(1, len(trigrams))

    # 4. Marcadores léxicos LLM (ES + EN)
    low_txt = seg_text.lower()
    hits_es = [p for p in _LLM_PHRASES_ES if p in low_txt]
    hits_en = [p for p in _LLM_PHRASES_EN if p in low_txt]
    phrase_hits = hits_es + hits_en

    # 5. Estructura simétrica Markdown (**Concepto:** ...) y rayas tipográficas (—)
    md_list_hits = len(_RE_MD_BOLD_LIST.findall(seg_text))
    em_dashes = seg_text.count("—")

    # 6. Caracteres Unicode invisibles
    inv_map = _detect_invisible_unicode(seg_text)
    inv_total = sum(inv_map.values())

    # Puntuación aditiva calibrada (base neutra 32)
    score = 32.0

    if len(sent_lens) >= 3:
        if burstiness < 0.24:
            score += 24.0
            reasons.append(f"Ritmo de frases muy uniforme (burstiness={burstiness:.2f})")
        elif burstiness < 0.34:
            score += 12.0
            reasons.append(f"Baja variación en longitud de frases (burstiness={burstiness:.2f})")
        elif burstiness > 0.58:
            score -= 16.0
            reasons.append(f"Variación natural amplia entre frases cortas y largas (burstiness={burstiness:.2f})")

    if 14.0 <= mean_len <= 26.0 and len(sent_lens) >= 3 and burstiness < 0.35:
        score += 7.0

    if phrase_hits:
        pts = min(28.0, len(phrase_hits) * 11.0)
        score += pts
        sample_p = ", ".join(f'"{p}"' for p in phrase_hits[:3])
        reasons.append(f"Expresiones frecuentes en LLMs ({sample_p})")

    if md_list_hits >= 2:
        score += min(18.0, md_list_hits * 5.5)
        reasons.append(f"Estructura de lista simétrica tipo asistente ({md_list_hits} ítems)")

    if em_dashes >= 2:
        score += min(10.0, em_dashes * 3.5)
        reasons.append(f"Uso reiterado de rayas tipográficas '—' ({em_dashes})")

    if inv_total >= 1:
        score += min(18.0, inv_total * 6.0)
        inv_lbl = ", ".join(f"{k}×{v}" for k, v in inv_map.items())
        reasons.append(f"Marcas Unicode invisibles detectadas ({inv_lbl})")

    if tri_rep_ratio > 0.08:
        score += 8.0
        reasons.append("Repetición de patrones sintácticos/trigramas")

    # Rasgos humanos: exclamaciones/preguntas retóricas coloquiales, primera persona informal, paréntesis cortos
    if re.search(r"[¿¡!?]{1,}|(\b(jaja|bueno|la verdad|creo que|a ver|ostras|vaya)\b)", low_txt):
        score -= 14.0
        reasons.append("Giros coloquiales o expresividad personal")

    if mattr < 0.54 and n_words >= 45:
        score += 6.0
    elif mattr > 0.78 and burstiness > 0.45:
        score -= 8.0

    if not reasons:
        reasons.append("Estilo equilibrado sin marcadores fuertes de LLM ni anomalías")

    return _clamp_pct(score), reasons, {"burstiness": burstiness, "mattr": mattr, "mean_len": mean_len}


def _inspect_document_metadata(file_path: Path) -> List[str]:
    """Inspecciona metadatos de PDF o DOCX buscando pistas de origen o edición."""
    findings: List[str] = []
    ext = file_path.suffix.lower()
    try:
        if ext == ".pdf":
            import pymupdf as fitz

            doc = fitz.open(str(file_path))
            try:
                meta = doc.metadata or {}
                creator = str(meta.get("creator") or "").strip()
                producer = str(meta.get("producer") or "").strip()
                author = str(meta.get("author") or "").strip()
                if creator or producer:
                    findings.append(f"Metadatos PDF — Creador: '{creator or '-'}' | Productor: '{producer or '-'}'")
                if author:
                    findings.append(f"Autor declarado en PDF: '{author}'")
            finally:
                doc.close()
        elif ext == ".docx":
            from docx import Document

            d = Document(str(file_path))
            cp = d.core_properties
            if cp.author or cp.last_modified_by:
                findings.append(
                    f"Propiedades DOCX — Autor: '{cp.author or '-'}' | Última edición: '{cp.last_modified_by or '-'}'"
                )
    except Exception as exc:
        logger.debug(f"No se pudieron leer metadatos de {file_path.name}: {exc}")
    return findings


# ------------------------------------------------------------------ Nivel 3: Clasificador ONNX opcional
class OnnxAITextClassifier:
    """Clasificador neuronal local en CPU mediante onnxruntime + tokenizers."""

    DEFAULT_REPO = DEFAULT_ONNX_REPO

    def __init__(self, model_dir: Optional[Path] = None) -> None:
        self.model_dir = Path(model_dir) if model_dir else (resolve_asset_dir("models") / "ai_detector_onnx")
        self._session = None
        self._tokenizer = None
        self._ai_label_idx: Optional[int] = None

    def _find_model_file(self) -> Optional[Path]:
        if not self.model_dir.exists():
            return None
        candidates = sorted(self.model_dir.rglob("*.onnx"))
        if not candidates:
            return None
        # Priorizar cuantizado INT8/Q8 si hay varios
        for cand in candidates:
            low = cand.name.lower()
            if "quant" in low or "int8" in low or "q8" in low:
                return cand
        return candidates[0]

    def _find_tokenizer_file(self) -> Optional[Path]:
        if not self.model_dir.exists():
            return None
        candidates = sorted(self.model_dir.rglob("tokenizer.json"))
        return candidates[0] if candidates else None

    def is_installed(self) -> bool:
        return self._find_model_file() is not None and self._find_tokenizer_file() is not None

    @classmethod
    def download_model(
        cls,
        repo_id: str = DEFAULT_ONNX_REPO,
        model_dir: Optional[Path] = None,
        progress_cb: Optional[Callable[[str], None]] = None,
    ) -> Path:
        """Descarga bajo demanda un clasificador ONNX desde Hugging Face al directorio local."""
        from huggingface_hub import snapshot_download

        target_dir = Path(model_dir) if model_dir else (resolve_asset_dir("models") / "ai_detector_onnx")
        target_dir.mkdir(parents=True, exist_ok=True)
        if progress_cb:
            progress_cb(f"Descargando clasificador ONNX '{repo_id}' en {target_dir.name}/...")

        snapshot_download(
            repo_id=repo_id.strip(),
            local_dir=str(target_dir),
            allow_patterns=[
                "*.onnx",
                "*.onnx_data",
                "*tokenizer*.json",
                "*config.json",
                "*vocab*",
                "*merges*",
                "*.spm",
            ],
        )
        inst = cls(target_dir)
        if not inst.is_installed():
            raise RuntimeError(
                f"El repositorio '{repo_id}' no contiene un par '.onnx' + 'tokenizer.json' compatible."
            )
        if progress_cb:
            progress_cb(f"✓ Clasificador ONNX listo en: {target_dir}")
        return target_dir

    def _ensure_loaded(self) -> bool:
        if self._session is not None and self._tokenizer is not None:
            return True
        onnx_p = self._find_model_file()
        tok_p = self._find_tokenizer_file()
        if onnx_p is None or tok_p is None:
            return False

        import onnxruntime as ort
        from tokenizers import Tokenizer

        sess_opts = ort.SessionOptions()
        sess_opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self._session = ort.InferenceSession(
            str(onnx_p),
            sess_options=sess_opts,
            providers=["CPUExecutionProvider"],
        )
        self._tokenizer = Tokenizer.from_file(str(tok_p))
        self._tokenizer.enable_truncation(max_length=512)

        # Detectar índice de clase IA en config.json si existe
        self._ai_label_idx = 1
        for cfg_p in self.model_dir.rglob("config.json"):
            try:
                cfg = json.loads(cfg_p.read_text(encoding="utf-8"))
                id2label = cfg.get("id2label") or {}
                for k, v in id2label.items():
                    lv = str(v).lower()
                    if any(tag in lv for tag in ("ai", "fake", "generated", "machine", "chatgpt", "llm")):
                        self._ai_label_idx = int(k)
                        break
                break
            except Exception:
                continue
        return True

    def predict_ai_probability(self, text: str) -> Optional[float]:
        """Devuelve probabilidad 0..100 de que el texto sea generado por IA, o None si no disponible."""
        if not text or not text.strip():
            return None
        try:
            if not self._ensure_loaded():
                return None
            import numpy as np

            enc = self._tokenizer.encode(text)
            input_ids = np.array([enc.ids], dtype=np.int64)
            attn_mask = np.array([enc.attention_mask], dtype=np.int64)
            type_ids = np.array([enc.type_ids], dtype=np.int64)

            expected = {inp.name for inp in self._session.get_inputs()}
            feeds: Dict[str, Any] = {}
            if "input_ids" in expected:
                feeds["input_ids"] = input_ids
            if "attention_mask" in expected:
                feeds["attention_mask"] = attn_mask
            if "token_type_ids" in expected:
                feeds["token_type_ids"] = type_ids

            logits = self._session.run(None, feeds)[0][0]
            logits_np = np.array(logits, dtype=np.float64)
            if logits_np.ndim == 0 or logits_np.size == 1:
                prob = _sigmoid(float(logits_np.reshape(-1)[0]))
                return _clamp_pct(prob * 100.0)

            shifted = logits_np - np.max(logits_np)
            probs = np.exp(shifted) / np.sum(np.exp(shifted))
            idx = self._ai_label_idx if (self._ai_label_idx is not None and self._ai_label_idx < len(probs)) else (len(probs) - 1)
            return _clamp_pct(float(probs[idx]) * 100.0)
        except Exception as exc:
            logger.warning(f"Error ejecutando clasificador ONNX: {exc}")
            return None


# ------------------------------------------------------------------ Motor principal
class AIDetector:
    """Orquestador de detección de contenido generado por IA (Documentos + Imágenes)."""

    def __init__(self, runtime=None, onnx_dir: Optional[Path] = None) -> None:
        self.runtime = runtime
        self.onnx = OnnxAITextClassifier(onnx_dir)

    def _get_runtime(self):
        if self.runtime is None:
            from .runtime_manager import LlamaRuntimeManager
            self.runtime = LlamaRuntimeManager.get_instance()
        return self.runtime

    def analyze_file(
        self,
        file_path: str,
        use_llm: bool = True,
        use_onnx: bool = True,
        progress_cb: Optional[Callable[[str], None]] = None,
    ) -> AIDetectionReport:
        path = Path(file_path)
        validate_input_file(path)
        cat = classify_file_category(path.suffix)
        if cat == "image":
            return self.analyze_image(str(path), use_llm=use_llm, progress_cb=progress_cb)

        from ..document_loader import DocumentLoader

        if progress_cb:
            progress_cb(f"Extrayendo texto de '{path.name}' para análisis de autoría...")
        doc_text, _stats = DocumentLoader.extract_text_smart(str(path), progress_cb=progress_cb)
        if not doc_text.strip():
            raise ValueError(f"No se pudo extraer texto legible de '{path.name}'.")

        meta_findings = _inspect_document_metadata(path)
        return self.analyze_text(
            text=doc_text,
            file_path=str(path),
            use_llm=use_llm,
            use_onnx=use_onnx,
            metadata_findings=meta_findings,
            progress_cb=progress_cb,
        )

    def _score_perplexity_with_llama(
        self,
        seg_text: str,
        progress_cb: Optional[Callable[[str], None]] = None,
    ) -> Tuple[Optional[float], Optional[float], Optional[str]]:
        """Calcula (perplexity, perplexity_score, motivo) usando evaluate_prompt_logprobs."""
        rt = self._get_runtime()
        lps = rt.evaluate_prompt_logprobs(seg_text, progress_cb=progress_cb)
        if not lps or len(lps) < 8:
            return None, None, None

        avg_lp = sum(lps) / len(lps)
        ppl = math.exp(min(10.0, max(-10.0, -avg_lp)))

        # Varianza local en ventanas de 12 tokens: los textos IA suelen ser muy homogéneos
        win_avgs = [
            sum(lps[i : i + 12]) / len(lps[i : i + 12])
            for i in range(0, len(lps), 12)
            if len(lps[i : i + 12]) >= 4
        ]
        local_std = statistics.pstdev(win_avgs) if len(win_avgs) >= 2 else 0.35

        # Calibración suave: PPL ~ 3..12 -> alta sospecha; > 22 -> baja sospecha
        base_score = _sigmoid((14.5 - ppl) / 4.2) * 100.0
        if local_std < 0.25:
            base_score = min(100.0, base_score + 8.0)
        elif local_std > 0.55:
            base_score = max(0.0, base_score - 8.0)

        p_score = _clamp_pct(base_score)
        if ppl <= 10.0:
            note = f"Perplejidad baja (PPL={ppl:.1f}, desv={local_std:.2f}): texto altamente predecible para el LLM"
        elif ppl <= 18.0:
            note = f"Perplejidad media (PPL={ppl:.1f}, desv={local_std:.2f})"
        else:
            note = f"Perplejidad alta (PPL={ppl:.1f}, desv={local_std:.2f}): redacción menos predecible"
        return round(ppl, 2), p_score, note

    def _score_llm_fallback_batch(
        self,
        segments_subset: List[Tuple[int, str]],
        progress_cb: Optional[Callable[[str], None]] = None,
    ) -> Dict[int, Tuple[float, str]]:
        """Respaldo Opción B si llama-server no devolviera logprobs de prompt."""
        if not segments_subset:
            return {}
        try:
            rt = self._get_runtime()
            items_txt = "\n\n".join(f"[{idx}] {txt[:700]}" for idx, txt in segments_subset[:8])
            prompt = (
                "Analiza estilísticamente los siguientes fragmentos numerados y estima para cada uno "
                "la probabilidad (0 a 100) de haber sido redactado por un LLM y un motivo breve en español. "
                'Responde SOLO con JSON válido: {"scores":[{"id":0,"ai_prob":75,"reason":"..."}]}.\n\n'
                + items_txt
            )
            raw = rt.chat_completion(
                messages=[
                    {"role": "system", "content": "Eres un analista lingüístico forense objetivo. Responde solo JSON."},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=700,
                temperature=0.1,
                with_vision=False,
                progress_cb=progress_cb,
            )
            m = re.search(r"\{.*\}", raw, re.DOTALL)
            if not m:
                return {}
            parsed = json.loads(m.group(0))
            out: Dict[int, Tuple[float, str]] = {}
            for entry in parsed.get("scores", []):
                sid = int(entry["id"])
                prob = _clamp_pct(float(entry["ai_prob"]))
                rsn = str(entry.get("reason", "")).strip()
                out[sid] = (prob, rsn)
            return out
        except Exception as exc:
            logger.debug(f"Fallback LLM batch no disponible: {exc}")
            return {}

    def analyze_text(
        self,
        text: str,
        file_path: str = "documento.txt",
        use_llm: bool = True,
        use_onnx: bool = True,
        metadata_findings: Optional[List[str]] = None,
        progress_cb: Optional[Callable[[str], None]] = None,
    ) -> AIDetectionReport:
        t0 = time.perf_counter()
        raw_segments = _segment_text_for_detection(text)
        if not raw_segments:
            raise ValueError("El documento no contiene suficiente texto para analizar.")

        engines_used = ["Estilometría + Forense Python"]
        onnx_active = bool(use_onnx and self.onnx.is_installed())
        if onnx_active:
            engines_used.append("Clasificador ONNX local")

        llm_active = False
        if use_llm:
            try:
                rt = self._get_runtime()
                if rt.tier.vlm_enabled and (rt.is_ready() or rt.is_models_present()):
                    llm_active = True
                    engines_used.append(f"Perplejidad {rt.tier.vlm_label}")
            except Exception:
                llm_active = False

        # Limitar evaluación LLM a los 40 bloques más largos si el documento es enorme
        eval_indices = set(range(len(raw_segments)))
        if len(raw_segments) > 40:
            ranked = sorted(range(len(raw_segments)), key=lambda i: len(raw_segments[i]), reverse=True)
            eval_indices = set(ranked[:40])

        segments_out: List[SegmentAnalysis] = []
        ppl_failed_count = 0

        for idx, seg_txt in enumerate(raw_segments):
            wc = len(_RE_WORD.findall(seg_txt))
            sty_score, reasons, _metrics = _analyze_segment_stylometry(seg_txt)

            ppl_val: Optional[float] = None
            ppl_score: Optional[float] = None
            onnx_score: Optional[float] = None

            if onnx_active and wc >= 15:
                if progress_cb:
                    progress_cb(f"Clasificando bloque {idx + 1}/{len(raw_segments)} con ONNX...")
                onnx_score = self.onnx.predict_ai_probability(seg_txt)
                if onnx_score is not None:
                    reasons.append(f"Clasificador ONNX: {onnx_score:.0f}% probabilidad IA")

            if llm_active and wc >= 20 and idx in eval_indices and ppl_failed_count < 2:
                if progress_cb:
                    progress_cb(f"Midiendo perplejidad (logprobs) en bloque {idx + 1}/{len(raw_segments)}...")
                ppl_val, ppl_score, ppl_note = self._score_perplexity_with_llama(seg_txt, progress_cb=progress_cb)
                if ppl_score is None:
                    ppl_failed_count += 1
                elif ppl_note:
                    reasons.append(ppl_note)

            segments_out.append(
                SegmentAnalysis(
                    index=idx + 1,
                    text=seg_txt,
                    char_count=len(seg_txt),
                    word_count=wc,
                    ai_probability=sty_score,
                    verdict=_verdict_for_prob(sty_score),
                    stylometry_score=sty_score,
                    perplexity=ppl_val,
                    perplexity_score=ppl_score,
                    onnx_score=onnx_score,
                    reasons=reasons,
                )
            )

        # Si logprobs falló en llama-server pero llm_active está encendido, usar evaluación por lotes Qwen3-VL
        if llm_active and ppl_failed_count >= 2 and all(s.perplexity_score is None for s in segments_out):
            if progress_cb:
                progress_cb("Evaluando bloques con análisis lingüístico Qwen3-VL...")
            subset = [(s.index, s.text) for s in segments_out if s.word_count >= 20][:8]
            fb_scores = self._score_llm_fallback_batch(subset, progress_cb=progress_cb)
            for s in segments_out:
                if s.index in fb_scores:
                    prob_fb, rsn_fb = fb_scores[s.index]
                    s.perplexity_score = prob_fb
                    if rsn_fb:
                        s.reasons.append(f"Evaluación Qwen3-VL: {rsn_fb}")

        # Fusión de puntuaciones por segmento
        for s in segments_out:
            if s.perplexity_score is not None and s.onnx_score is not None:
                fused = 0.25 * s.stylometry_score + 0.35 * s.perplexity_score + 0.40 * s.onnx_score
            elif s.perplexity_score is not None:
                fused = 0.40 * s.stylometry_score + 0.60 * s.perplexity_score
            elif s.onnx_score is not None:
                fused = 0.35 * s.stylometry_score + 0.65 * s.onnx_score
            else:
                fused = s.stylometry_score

            s.ai_probability = _clamp_pct(fused)
            s.verdict = _verdict_for_prob(s.ai_probability)

        # Contraste intra-documento para detectar documentos mixtos (ej. 20% humano / 80% IA)
        summary_notes: List[str] = []
        probs = [s.ai_probability for s in segments_out if s.word_count >= 15]
        if len(probs) >= 3:
            min_p, max_p = min(probs), max(probs)
            if (max_p - min_p) >= 28.0:
                summary_notes.append(
                    f"Autoría mixta probable detectada: coexisten bloques con perfil humano (~{min_p:.0f}% IA) "
                    f"y bloques con fuerte señal de IA (~{max_p:.0f}% IA)."
                )

        # Porcentaje global ponderado por número de palabras
        total_words = sum(max(1, s.word_count) for s in segments_out)
        weighted_ai = sum(s.ai_probability * max(1, s.word_count) for s in segments_out) / max(1, total_words)
        if total_words < 40:
            # Atenuar extremos en textos muy breves
            weighted_ai = 0.5 * weighted_ai + 0.5 * 45.0
            conf_lbl = "Baja (texto muy corto, < 40 palabras)"
            summary_notes.append("El documento tiene menos de 40 palabras; la fiabilidad estadística es limitada.")
        elif llm_active or onnx_active:
            conf_lbl = "Alta (análisis multi-señal local)"
        else:
            conf_lbl = "Media (solo estilometría Python; activa Qwen3-VL u ONNX para mayor precisión)"

        ai_pct = _clamp_pct(weighted_ai)
        human_pct = _clamp_pct(100.0 - ai_pct)
        elapsed = time.perf_counter() - t0

        return AIDetectionReport(
            file_path=file_path,
            file_name=Path(file_path).name,
            file_kind="document",
            ai_percentage=ai_pct,
            human_percentage=human_pct,
            confidence_label=conf_lbl,
            engines_used=engines_used,
            segments=segments_out,
            summary_notes=summary_notes,
            metadata_findings=metadata_findings or [],
            elapsed_seconds=round(elapsed, 2),
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )

    # ------------------------------------------------------------------ Imágenes (C2PA/EXIF + Forense + Qwen3-VL)
    def analyze_image(
        self,
        image_path: str,
        use_llm: bool = True,
        progress_cb: Optional[Callable[[str], None]] = None,
    ) -> AIDetectionReport:
        t0 = time.perf_counter()
        p = Path(image_path)
        if progress_cb:
            progress_cb(f"Inspeccionando metadatos y estructura forense de '{p.name}'...")

        from PIL import Image

        raw_bytes = p.read_bytes()
        head_tail = (raw_bytes[:262144] + b"\n" + raw_bytes[-65536:]).decode("latin-1", errors="ignore").lower()

        meta_score = 45.0
        meta_reasons: List[str] = []
        meta_findings: List[str] = []

        ai_markers = [
            ("trainedalgorithmicmedia", "Marca estándar C2PA/IPTC 'trainedAlgorithmicMedia' (contenido generado por IA)"),
            ("c2pa", "Contenedor de procedencia C2PA detectado en el fichero"),
            ("midjourney", "Firma de herramienta 'Midjourney' en metadatos"),
            ("dall-e", "Firma de herramienta 'DALL-E' en metadatos"),
            ("stable diffusion", "Parámetros de generación 'Stable Diffusion' embebidos"),
            ("comfyui", "Flujo de trabajo 'ComfyUI' embebido en la imagen"),
            ("automatic1111", "Metadatos de 'Automatic1111' detectados"),
            ("adobe firefly", "Firma de 'Adobe Firefly' detectada"),
            ("ideogram", "Firma de 'Ideogram' detectada"),
            ("synthid", "Referencia 'SynthID' detectada"),
        ]

        explicit_ai_hit = False
        for kw, msg in ai_markers:
            if kw in head_tail:
                meta_findings.append(msg)
                meta_reasons.append(msg)
                if kw != "c2pa":
                    explicit_ai_hit = True

        with Image.open(io.BytesIO(raw_bytes)) as img:
            width, height = img.size
            info_keys = list(img.info.keys())
            for k in ("parameters", "prompt", "workflow"):
                if k in img.info and str(img.info[k]).strip():
                    explicit_ai_hit = True
                    msg = f"Chunk PNG '{k}' con prompt/semilla de generación IA"
                    meta_findings.append(msg)
                    meta_reasons.append(msg)

            exif = img.getexif()
            make = str(exif.get(271, "")).strip()
            model = str(exif.get(272, "")).strip()
            software = str(exif.get(305, "")).strip()
            if software:
                meta_findings.append(f"Software EXIF: {software}")
            if make or model:
                meta_findings.append(f"Cámara EXIF: {make} {model}".strip())
                if not explicit_ai_hit:
                    meta_score = 20.0
                    meta_reasons.append(f"Contiene metadatos EXIF de cámara física ({make} {model})".strip())
            elif not explicit_ai_hit:
                meta_reasons.append(f"Sin datos EXIF de cámara física ({width}x{height}px; chunks: {', '.join(info_keys[:5]) or 'ninguno'})")

        if explicit_ai_hit:
            meta_score = 95.0

        # Capa 2: Análisis forense OpenCV (ELA + ruido alta frecuencia)
        forensic_score = 45.0
        forensic_reasons: List[str] = []
        try:
            import cv2
            import numpy as np

            with Image.open(io.BytesIO(raw_bytes)) as img_rgb:
                conv = img_rgb.convert("RGB")
                buf = io.BytesIO()
                conv.save(buf, format="JPEG", quality=90)
                buf.seek(0)
                recomp = Image.open(buf).convert("RGB")
                diff = np.abs(np.asarray(conv, dtype=np.float32) - np.asarray(recomp, dtype=np.float32))
                ela_mean = float(np.mean(diff))
                ela_std = float(np.std(diff))

                gray = cv2.cvtColor(np.asarray(conv), cv2.COLOR_RGB2GRAY)
                lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
                forensic_reasons.append(f"ELA medio={ela_mean:.2f} (desv={ela_std:.2f}) | Varianza Laplaciana={lap_var:.1f}")
                if ela_std < 2.2 and lap_var < 120.0:
                    forensic_score = 62.0
                    forensic_reasons.append("Textura global muy suave y error de compresión homogéneo")
                elif ela_std > 6.5 and lap_var > 350.0:
                    forensic_score = 32.0
                    forensic_reasons.append("Ruido de sensor y bordes naturales heterogéneos")
        except Exception as exc:
            forensic_reasons.append(f"Análisis forense OpenCV omitido: {exc}")

        segments: List[SegmentAnalysis] = [
            SegmentAnalysis(
                index=1,
                text="Capa 1 — Metadatos EXIF, C2PA, XMP y chunks PNG",
                char_count=0,
                word_count=25,
                ai_probability=_clamp_pct(meta_score),
                verdict=_verdict_for_prob(meta_score),
                stylometry_score=_clamp_pct(meta_score),
                reasons=meta_reasons,
            ),
            SegmentAnalysis(
                index=2,
                text="Capa 2 — Análisis forense de compresión (ELA) y ruido espacial",
                char_count=0,
                word_count=20,
                ai_probability=_clamp_pct(forensic_score),
                verdict=_verdict_for_prob(forensic_score),
                stylometry_score=_clamp_pct(forensic_score),
                reasons=forensic_reasons,
            ),
        ]

        engines_used = ["Metadatos EXIF/C2PA/PNG", "Forense ELA + OpenCV"]
        vlm_score: Optional[float] = None

        if use_llm:
            try:
                rt = self._get_runtime()
                if rt.tier.vlm_enabled and (rt.is_ready() or rt.is_models_present()):
                    if progress_cb:
                        progress_cb(f"Revisando artefactos visuales de '{p.name}' con Qwen3-VL...")
                    with Image.open(io.BytesIO(raw_bytes)) as img_v:
                        data_uri = rt.pil_image_to_base64_uri(img_v, max_side=1280)
                    raw_vlm = rt.chat_completion(
                        messages=[
                            {
                                "role": "system",
                                "content": (
                                    "Eres un perito forense visual. Evalúa si la imagen parece generada por IA "
                                    "(manos, simetrías, iluminación plástica, texto deformado) o una fotografía/captura real. "
                                    'Responde SOLO JSON: {"ai_probability": 0-100, "findings": ["motivo 1", "motivo 2"]}.'
                                ),
                            },
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": "Analiza esta imagen y devuelve el JSON solicitado."},
                                    {"type": "image_url", "image_url": {"url": data_uri}},
                                ],
                            },
                        ],
                        max_tokens=450,
                        temperature=0.1,
                        with_vision=True,
                        progress_cb=progress_cb,
                    )
                    m = re.search(r"\{.*\}", raw_vlm, re.DOTALL)
                    if m:
                        parsed = json.loads(m.group(0))
                        vlm_score = _clamp_pct(float(parsed.get("ai_probability", 50.0)))
                        vlm_findings = [str(f) for f in parsed.get("findings", []) if str(f).strip()]
                        engines_used.append(f"Visión {rt.tier.vlm_label}")
                        segments.append(
                            SegmentAnalysis(
                                index=3,
                                text="Capa 3 — Inspección visual multimodal (Qwen3-VL)",
                                char_count=0,
                                word_count=30,
                                ai_probability=vlm_score,
                                verdict=_verdict_for_prob(vlm_score),
                                stylometry_score=vlm_score,
                                reasons=vlm_findings or ["Evaluación visual multimodal completada."],
                            )
                        )
            except Exception as exc:
                logger.debug(f"Revisión visual Qwen3-VL omitida: {exc}")

        if explicit_ai_hit:
            total_ai = max(88.0, meta_score)
            conf_lbl = "Alta (firma explícita de generador IA en metadatos)"
        elif vlm_score is not None:
            total_ai = 0.35 * meta_score + 0.20 * forensic_score + 0.45 * vlm_score
            conf_lbl = "Media (metadatos + forense + revisión visual Qwen3-VL)"
        else:
            total_ai = 0.55 * meta_score + 0.45 * forensic_score
            conf_lbl = "Baja-Media (solo metadatos y forense sin firma explícita)"

        ai_pct = _clamp_pct(total_ai)
        return AIDetectionReport(
            file_path=str(p),
            file_name=p.name,
            file_kind="image",
            ai_percentage=ai_pct,
            human_percentage=_clamp_pct(100.0 - ai_pct),
            confidence_label=conf_lbl,
            engines_used=engines_used,
            segments=segments,
            summary_notes=[
                "Las redes sociales y capturas suelen eliminar metadatos EXIF/C2PA; su ausencia no demuestra origen IA por sí sola."
            ],
            metadata_findings=meta_findings,
            elapsed_seconds=round(time.perf_counter() - t0, 2),
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )


# ------------------------------------------------------------------ Render HTML y Exportación
def render_report_html(
    report: AIDetectionReport,
    palette: Optional[Dict[str, str]] = None,
    filter_mode: str = "all",
) -> str:
    """Genera HTML accesible con código de color (🔴 / 🟡 / 🟢) para QTextBrowser o informe .html."""
    p = palette or {
        "bg": "#ffffff",
        "fg": "#0f172a",
        "muted": "#475569",
        "accent": "#1d4ed8",
        "ok": "#15803d",
        "warn": "#b45309",
        "tab_bg": "#f8fafc",
        "is_dark": "0",
    }
    is_dark = p.get("is_dark") == "1"

    colors_map = {
        "ai_high": ("#ef4444" if is_dark else "#dc2626", "rgba(239,68,68,0.14)" if is_dark else "#fef2f2", "🔴 Alta sospecha IA"),
        "mixed": ("#f59e0b" if is_dark else "#d97706", "rgba(245,158,11,0.14)" if is_dark else "#fffbeb", "🟡 Dudoso / Mixto"),
        "human_likely": ("#22c55e" if is_dark else "#16a34a", "rgba(34,197,94,0.13)" if is_dark else "#f0fdf4", "🟢 Probable humano"),
    }

    ai_w = max(0.0, min(100.0, report.ai_percentage))
    hum_w = max(0.0, 100.0 - ai_w)
    bar_ai_col = "#dc2626" if ai_w >= 65 else ("#d97706" if ai_w >= 40 else "#16a34a")

    notes_html = "".join(f"<li>{_html.escape(n)}</li>" for n in report.summary_notes)
    meta_html = "".join(f"<li>{_html.escape(m)}</li>" for m in report.metadata_findings)

    visible_segs = [
        s
        for s in report.segments
        if filter_mode == "all"
        or (filter_mode == "suspicious" and s.verdict in ("ai_high", "mixed"))
        or (filter_mode == "high" and s.verdict == "ai_high")
    ]

    seg_cards: List[str] = []
    for s in visible_segs:
        b_col, bg_col, badge_txt = colors_map.get(s.verdict, colors_map["mixed"])
        metrics_parts = [f"Estilometría: {s.stylometry_score:.0f}%"]
        if s.perplexity is not None:
            metrics_parts.append(f"PPL: {s.perplexity:.1f} ({s.perplexity_score:.0f}%)")
        elif s.perplexity_score is not None:
            metrics_parts.append(f"LLM: {s.perplexity_score:.0f}%")
        if s.onnx_score is not None:
            metrics_parts.append(f"ONNX: {s.onnx_score:.0f}%")
        metrics_str = " | ".join(metrics_parts)
        reasons_li = "".join(f"<li>{_html.escape(r)}</li>" for r in s.reasons)

        seg_cards.append(
            f'<div style="border:1px solid {b_col};border-left:5px solid {b_col};background:{bg_col};'
            f'border-radius:6px;padding:9px 11px;margin:8px 0;">'
            f'<div style="margin-bottom:4px;">'
            f'<b style="color:{b_col};">{badge_txt} — {s.ai_probability:.0f}% IA</b> '
            f'<span style="color:{p["muted"]};font-size:0.9em;">(Bloque #{s.index} · {s.word_count} pal. · {_html.escape(metrics_str)})</span>'
            f'</div>'
            f'<div style="color:{p["fg"]};margin:4px 0 6px 0;white-space:pre-wrap;">{_html.escape(s.text)}</div>'
            f'<ul style="margin:2px 0 0 18px;padding-left:0;color:{p["muted"]};font-size:0.9em;">{reasons_li}</ul>'
            f'</div>'
        )

    if not seg_cards:
        seg_cards.append(
            f'<div style="padding:12px;color:{p["muted"]};">No hay bloques que coincidan con el filtro seleccionado.</div>'
        )

    return f"""
    <div style="font-family:sans-serif;color:{p['fg']};">
      <div style="border:1px solid {p['accent']};background:{p['tab_bg']};border-radius:8px;padding:12px;margin-bottom:10px;">
        <div style="font-size:1.15em;font-weight:bold;color:{p['accent']};margin-bottom:6px;">
          🕵️ Informe de Detección de IA — {_html.escape(report.file_name)}
        </div>
        <div style="margin-bottom:6px;">
          <span style="font-size:1.25em;font-weight:bold;color:{bar_ai_col};">{report.ai_percentage:.1f}% probable IA</span>
          &nbsp;/&nbsp;
          <span style="font-size:1.1em;font-weight:bold;color:{p['ok']};">{report.human_percentage:.1f}% probable humano</span>
          &nbsp;&nbsp;<span style="color:{p['muted']};">({report.elapsed_seconds:.2f}s)</span>
        </div>
        <table width="100%" cellspacing="0" cellpadding="0" style="height:12px;border-radius:6px;overflow:hidden;margin-bottom:8px;">
          <tr>
            <td width="{ai_w:.0f}%" bgcolor="{bar_ai_col}" style="height:10px;"></td>
            <td width="{hum_w:.0f}%" bgcolor="#16a34a" style="height:10px;"></td>
          </tr>
        </table>
        <div style="font-size:0.92em;color:{p['muted']};">
          <b>Fiabilidad:</b> {_html.escape(report.confidence_label)}<br/>
          <b>Motores:</b> {_html.escape(', '.join(report.engines_used))}
        </div>
        {f'<ul style="margin:6px 0 0 18px;color:{p["warn"]};">{notes_html}</ul>' if notes_html else ''}
        {f'<ul style="margin:4px 0 0 18px;color:{p["muted"]};font-size:0.9em;">{meta_html}</ul>' if meta_html else ''}
      </div>
      <div style="background:rgba(245,158,11,0.12);border:1px solid {p['warn']};border-radius:6px;padding:7px 10px;margin-bottom:10px;font-size:0.88em;color:{p['fg']};">
        ⚖️ {_html.escape(report.disclaimer)}
      </div>
      {''.join(seg_cards)}
    </div>
    """


def export_ai_detection_report(
    report: AIDetectionReport,
    output_path: str,
    output_format: str = "html",
) -> str:
    """Exporta el informe de detección de IA a HTML, PDF, DOCX o JSON."""
    fmt = output_format.lower().lstrip(".")
    out_p = Path(output_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    if fmt == "html":
        html_doc = (
            "<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'>"
            f"<title>Detección IA — {_html.escape(report.file_name)}</title></head>"
            f"<body style='max-width:960px;margin:24px auto;padding:0 16px;'>{render_report_html(report)}</body></html>"
        )
        out_p.write_text(html_doc, encoding="utf-8")
        return str(out_p)

    if fmt == "json":
        payload = {
            "file_name": report.file_name,
            "file_kind": report.file_kind,
            "ai_percentage": report.ai_percentage,
            "human_percentage": report.human_percentage,
            "confidence_label": report.confidence_label,
            "engines_used": report.engines_used,
            "summary_notes": report.summary_notes,
            "metadata_findings": report.metadata_findings,
            "disclaimer": report.disclaimer,
            "timestamp": report.timestamp,
            "segments": [
                {
                    "index": s.index,
                    "verdict": s.verdict,
                    "ai_probability": s.ai_probability,
                    "word_count": s.word_count,
                    "stylometry_score": s.stylometry_score,
                    "perplexity": s.perplexity,
                    "perplexity_score": s.perplexity_score,
                    "onnx_score": s.onnx_score,
                    "reasons": s.reasons,
                    "text": s.text,
                }
                for s in report.segments
            ],
        }
        out_p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return str(out_p)

    if fmt == "docx":
        from docx import Document

        doc = Document()
        doc.add_heading(f"Informe de Detección de IA — {report.file_name}", level=1)
        doc.add_paragraph(
            f"Resultado global: {report.ai_percentage:.1f}% probable IA / {report.human_percentage:.1f}% probable humano\n"
            f"Fiabilidad: {report.confidence_label}\n"
            f"Motores: {', '.join(report.engines_used)}\n"
            f"Fecha: {report.timestamp}"
        )
        doc.add_paragraph(report.disclaimer)
        for note in report.summary_notes:
            doc.add_paragraph(f"• {note}")
        doc.add_heading("Análisis por bloques", level=2)
        labels = {"ai_high": "ALTA SOSPECHA IA", "mixed": "DUDOSO / MIXTO", "human_likely": "PROBABLE HUMANO"}
        for s in report.segments:
            doc.add_heading(f"Bloque #{s.index} — {labels.get(s.verdict, s.verdict)} ({s.ai_probability:.0f}% IA)", level=3)
            doc.add_paragraph(s.text)
            doc.add_paragraph("Motivos: " + "; ".join(s.reasons))
        doc.save(str(out_p))
        return str(out_p)

    if fmt == "pdf":
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
        from ..office_loader import _register_unicode_pdf_font

        font_name = _register_unicode_pdf_font()
        styles = getSampleStyleSheet()
        h1 = ParagraphStyle("AIH1", parent=styles["Heading1"], fontName=font_name, fontSize=14, spaceAfter=8)
        h2 = ParagraphStyle("AIH2", parent=styles["Heading2"], fontName=font_name, fontSize=11, spaceBefore=8, spaceAfter=4)
        body = ParagraphStyle("AIBody", parent=styles["Normal"], fontName=font_name, fontSize=9, leading=12)
        small = ParagraphStyle("AISmall", parent=styles["Normal"], fontName=font_name, fontSize=8, leading=10, textColor=colors.HexColor("#475569"))

        story = [
            Paragraph(_html.escape(f"Informe de Detección de IA — {report.file_name}"), h1),
            Paragraph(
                _html.escape(
                    f"Estimación global: {report.ai_percentage:.1f}% IA / {report.human_percentage:.1f}% humano "
                    f"| Fiabilidad: {report.confidence_label}"
                ),
                body,
            ),
            Spacer(1, 4),
            Paragraph(_html.escape(report.disclaimer), small),
            Spacer(1, 8),
        ]
        summary_tbl = Table(
            [
                ["Bloque", "Veredicto", "% IA", "Palabras", "Motivo principal"],
                *[
                    [
                        f"#{s.index}",
                        s.verdict,
                        f"{s.ai_probability:.0f}%",
                        str(s.word_count),
                        Paragraph(_html.escape(s.reasons[0] if s.reasons else ""), small),
                    ]
                    for s in report.segments
                ],
            ],
            colWidths=[45, 75, 42, 48, 320],
            repeatRows=1,
        )
        summary_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        story.extend([summary_tbl, Spacer(1, 10)])
        for s in report.segments:
            story.append(Paragraph(_html.escape(f"Bloque #{s.index} ({s.ai_probability:.0f}% IA — {s.verdict})"), h2))
            story.append(Paragraph(_html.escape(s.text), body))
            story.append(Paragraph(_html.escape("Motivos: " + "; ".join(s.reasons)), small))
            story.append(Spacer(1, 6))

        pdf_doc = SimpleDocTemplate(str(out_p), pagesize=A4, leftMargin=28, rightMargin=28, topMargin=28, bottomMargin=28)
        pdf_doc.build(story)
        return str(out_p)

    raise ValueError(f"Formato de informe no soportado: {output_format}")
