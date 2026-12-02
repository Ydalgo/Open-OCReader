"""Pruebas unitarias de carga ofimatica, validacion y scoping [DOC-N] en Chat Multi-Documento."""

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


class _FakeRuntimeTier:
    tier_name = "cpu_low"
    max_chat_docs = 6
    max_context_chars = 8000
    embed_enabled = False
    embed_label = "disabled"


class _FakeRuntime:
    def __init__(self):
        self.tier = _FakeRuntimeTier()
        self.prompts = []

    def chat_completion(self, messages, **_kwargs):
        self.prompts.append(messages[-1]["content"])
        return "Respuesta de prueba basada unicamente en el contexto activo."


class TestOfficeAndMultiDocChat(unittest.TestCase):
    def test_spreadsheet_and_text_loaders(self):
        import openpyxl
        from open_ocreader.office_loader import extract_office_content
        from open_ocreader.security import validate_input_file

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # CSV
            csv_file = tmp_path / "ventas.csv"
            with open(csv_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Producto", "Importe"])
                writer.writerow(["Licencia Pro", "1200"])

            validate_input_file(csv_file)
            csv_doc = extract_office_content(csv_file)
            self.assertIn("Licencia Pro", csv_doc.text)

            # XLSX
            xlsx_file = tmp_path / "presupuesto.xlsx"
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Resumen"
            ws.append(["Concepto", "Total"])
            ws.append(["Auditoria", 4500])
            wb.save(xlsx_file)

            validate_input_file(xlsx_file)
            xlsx_doc = extract_office_content(xlsx_file)
            self.assertIn("Auditoria", xlsx_doc.text)
            self.assertIn("4500", xlsx_doc.text)

            # JSON
            json_file = tmp_path / "config.json"
            json_file.write_text(json.dumps({"proyecto": "Open OCReader"}), encoding="utf-8")
            validate_input_file(json_file)
            json_doc = extract_office_content(json_file)
            self.assertIn("Open OCReader", json_doc.text)

    def test_multi_doc_chat_respects_doc_n_and_selected_paths(self):
        from open_ocreader.ai.multi_doc_chat import MultiDocumentChat

        fake_rt = _FakeRuntime()
        chat = MultiDocumentChat(runtime=fake_rt)

        with tempfile.TemporaryDirectory() as tmp:
            p1 = Path(tmp) / "alpha.txt"
            p2 = Path(tmp) / "beta.txt"
            p1.write_text("Documento Alpha trata exclusivamente sobre paneles solares.", encoding="utf-8")
            p2.write_text("Documento Beta trata exclusivamente sobre turbinas eolicas.", encoding="utf-8")

            chat.add_document(str(p1))
            chat.add_document(str(p2))
            answer, _refs = chat.ask("Resume el contenido de [DOC-1]", selected_paths=[str(p1), str(p2)])

            self.assertTrue(answer)
            if hasattr(chat, "turns") and chat.turns:
                self.assertEqual(chat.turns[-1].active_doc_ids, ["DOC-1"])
            self.assertIn("paneles solares", fake_rt.prompts[-1])
            self.assertNotIn("turbinas eolicas", fake_rt.prompts[-1])


if __name__ == "__main__":
    unittest.main()
