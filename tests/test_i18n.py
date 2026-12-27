import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.i18n import STRINGS, detect_system_lang, resolve_lang, tr  # noqa: E402
from tools.tracker_logic import format_map_label  # noqa: E402


class TestI18n(unittest.TestCase):
    def test_resolve_explicit_languages(self):
        self.assertEqual(resolve_lang("en"), "en")
        self.assertEqual(resolve_lang("es"), "es")

    def test_detect_system_lang_defaults_to_english_outside_spanish(self):
        with mock.patch.dict(os.environ, {"P4AP_LANG": "fr_FR"}, clear=False):
            self.assertEqual(detect_system_lang(), "en")
        with mock.patch.dict(os.environ, {"P4AP_LANG": "de_DE"}, clear=False):
            self.assertEqual(detect_system_lang(), "en")
        with mock.patch.dict(os.environ, {"P4AP_LANG": "es_PE"}, clear=False):
            self.assertEqual(detect_system_lang(), "es")

    def test_all_keys_exist_in_both_languages(self):
        self.assertEqual(set(STRINGS["en"].keys()), set(STRINGS["es"].keys()))
        self.assertEqual(tr("tab_map", "en"), "Map")
        self.assertEqual(tr("tab_map", "es"), "Mapa")

    def test_map_labels_bilingual(self):
        self.assertEqual(format_map_label("Area001/day", lang="en"), "Sun-Speckled Terrace (Area001/day)")
        self.assertEqual(format_map_label("Area001/day", lang="es"), "Patio soleado (Area001/day)")
        self.assertEqual(format_map_label("Cave003/Cave003_F01", lang="en"), "Cave 3 · Floor 2 (Cave003/Cave003_F01)")
        self.assertEqual(format_map_label("Cave003/Cave003_F01", lang="es"), "Cueva 3 · Piso 2 (Cave003/Cave003_F01)")


if __name__ == "__main__":
    unittest.main()
