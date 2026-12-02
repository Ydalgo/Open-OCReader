"""Pruebas unitarias del detector hibrido de contenido generado por IA (Opcion D)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


class TestAIDetector(unittest.TestCase):
    def test_analyze_text_and_export_reports(self):
        from open_ocreader.ai.ai_detector import (
            AIDetector,
            export_ai_detection_report,
            render_report_html,
        )

        detector = AIDetector(runtime=None)
        sample_text = (
            "Ayer estuve revisando las facturas de marzo en la oficina y la verdad es que "
            "faltaban dos recibos del proveedor de papel, asi que llame por telefono.\n\n"
            "En conclusion, es fundamental destacar que la implementacion integral de soluciones "
            "tecnologicas innovadoras permite optimizar de manera significativa los procesos "
            "operativos en diversos ambitos organizacionales, garantizando resultados sostenibles."
        )

        report = detector.analyze_text(sample_text, file_path="muestra.txt", use_llm=False, use_onnx=False)
        self.assertGreaterEqual(report.ai_percentage, 0.0)
        self.assertLessEqual(report.ai_percentage, 100.0)
        self.assertGreaterEqual(len(report.segments), 2)

        html = render_report_html(report)
        self.assertIn("muestra.txt", html)

        with tempfile.TemporaryDirectory() as tmp:
            out_json = Path(tmp) / "reporte.json"
            out_html = Path(tmp) / "reporte.html"
            export_ai_detection_report(report, str(out_json), output_format="json")
            export_ai_detection_report(report, str(out_html), output_format="html")

            data = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertIn("ai_percentage", data)
            self.assertTrue(out_html.exists())

    def test_analyze_image_basic_forensics(self):
        from open_ocreader.ai.ai_detector import AIDetector

        detector = AIDetector(runtime=None)
        with tempfile.TemporaryDirectory() as tmp:
            img_path = Path(tmp) / "test_img.png"
            Image.new("RGB", (256, 256), color=(120, 140, 160)).save(img_path)
            report = detector.analyze_image(str(img_path), use_llm=False)
            self.assertEqual(report.file_kind, "image")
            self.assertGreaterEqual(report.ai_percentage, 0.0)
            self.assertLessEqual(report.ai_percentage, 100.0)


if __name__ == "__main__":
    unittest.main()
