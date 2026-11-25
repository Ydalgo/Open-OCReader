"""
Motor de OCR especializado en letra manuscrita mediante VLM local (Qwen3-VL).
"""

from typing import Callable, Optional
from PIL import Image
from .runtime_manager import LlamaRuntimeManager


class HandwritingOCREngine:
    """
    Transcribe documentos con escritura manuscrita o caligrafía difícil
    aprovechando la comprensión visual y contextual de Qwen3-VL.
    """

    def __init__(self, runtime: Optional[LlamaRuntimeManager] = None):
        self.runtime = runtime or LlamaRuntimeManager.get_instance()

    def transcribe_image(
        self,
        image: Image.Image,
        progress_cb: Optional[Callable[[str], None]] = None,
    ) -> str:
        """
        Lee y transcribe fielmente todo el texto (manuscrito o impreso) de una imagen.
        """
        if progress_cb:
            progress_cb("Preparando imagen para lectura visual con Qwen3-VL...")

        image_uri = self.runtime.pil_image_to_base64_uri(image, max_side=1600)

        system_prompt = (
            "Eres un especialista en paleografía y transcripción OCR de documentos manuscritos e impresos.\n"
            "Lee atentamente la imagen y transcribe con máxima fidelidad TODO el texto que aparece en ella.\n"
            "REGLAS ESTRICTAS:\n"
            "1. Respeta el orden de lectura natural, los saltos de línea y la estructura (tablas, listas).\n"
            "2. No resumas, no traduzcas ni añadas explicaciones previas o posteriores.\n"
            "3. Si una palabra manuscrita es ambigua, dedúcela por contexto sin inventar frases que no existan."
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Transcribe íntegramente el texto de esta imagen:"},
                    {"type": "image_url", "image_url": {"url": image_uri}},
                ],
            },
        ]

        return self.runtime.chat_completion(
            messages=messages,
            max_tokens=2048,
            temperature=0.1,
            with_vision=True,
            progress_cb=progress_cb,
        )
