from pathlib import Path
import tempfile
import unittest

from client.bridge import write_native_catalog
from tools.i18n_options import ap_meta


class TestSparkliumChecks(unittest.TestCase):
    def test_write_native_catalog_emits_sparklium_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "locations.native"
            session = {"seed": "test-spark", "team": 0, "slot": 1}
            slot = {"sparklium_milestones": [100, 500, 1000, 1500, 13000]}
            write_native_catalog(out, session, slot, [], [])
            lines = out.read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(lines[0], "P4LOC1")
            s_rows = [ln for ln in lines if ln.startswith("S ")]
            self.assertEqual(len(s_rows), 5)
            self.assertEqual(s_rows[0], f"S * 100 {0x504BA300}")
            self.assertEqual(s_rows[1], f"S * 500 {0x504BA304}")
            self.assertEqual(s_rows[-1], f"S * 13000 {0x504BA381}")

    def test_i18n_sparklium_meta_both_langs(self):
        for lang in ("en", "es"):
            label, desc, choices = ap_meta("sparklium_checks", lang)
            self.assertTrue(label)
            self.assertTrue(desc)
            self.assertEqual(set(choices.keys()), {"off", "every_100", "every_500", "every_1000", "area_thresholds"})


if __name__ == "__main__":
    unittest.main()
