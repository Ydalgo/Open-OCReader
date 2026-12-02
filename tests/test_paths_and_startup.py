"""Pruebas unitarias de resolucion de rutas (estandar-proyectos) y arranque diferido."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


class TestPathsAndStartup(unittest.TestCase):
    def test_lazy_package_imports_do_not_load_heavy_modules(self):
        import subprocess

        code = (
            "import sys; sys.path.insert(0, 'src'); "
            "import open_ocreader, open_ocreader.ai; "
            "heavy = [m for m in ('PySide6', 'cv2', 'fitz', 'pypdfium2', 'rapidocr_onnxruntime') if m in sys.modules]; "
            "assert hasattr(open_ocreader, '__version__'); "
            "assert 'AIDetector' in open_ocreader.ai.__all__; "
            "assert not heavy, f'Heavy modules loaded: {heavy}'"
        )
        res = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, res.stderr or res.stdout)

    def test_standard_project_dirs_resolve(self):
        from open_ocreader.gui_common import resolve_ico_dir
        from open_ocreader.logger import get_logs_dir
        from open_ocreader.paths import (
            get_app_base_dir,
            get_cache_dir,
            get_config_dir,
            resolve_asset_dir,
        )

        self.assertEqual(get_app_base_dir(), REPO_ROOT)
        self.assertTrue(get_cache_dir().as_posix().endswith("datos/cache"))
        self.assertTrue(get_config_dir().as_posix().endswith("datos/config"))
        self.assertTrue(get_logs_dir().as_posix().endswith("datos/logs"))

        ico_dir = resolve_ico_dir()
        self.assertIsNotNone(ico_dir)
        self.assertTrue((ico_dir / "Open_OCReader.png").exists())
        self.assertIn("recursos", ico_dir.parts)

        bin_dir = resolve_asset_dir("binarios")
        models_dir = resolve_asset_dir("modelos")
        self.assertEqual(bin_dir.name, "binarios")
        self.assertTrue(models_dir.as_posix().endswith("datos/modelos"))

    def test_env_override_for_data_dir(self):
        from open_ocreader.paths import get_cache_dir, resolve_asset_dir

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"OPEN_OCREADER_DATA_DIR": tmp}):
                self.assertEqual(get_cache_dir(), Path(tmp) / "datos" / "cache")
                self.assertEqual(resolve_asset_dir("binarios"), Path(tmp) / "binarios")
                self.assertEqual(resolve_asset_dir("modelos"), Path(tmp) / "datos" / "modelos")


if __name__ == "__main__":
    unittest.main()
