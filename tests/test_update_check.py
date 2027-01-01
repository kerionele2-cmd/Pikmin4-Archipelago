import json
from pathlib import Path
import tempfile
import unittest

from tools.build_pluckomp_ap import STAMP_NAME, is_recomp_outdated, native_build_signature
from tools.update_check import is_newer_tag, parse_version_key


class UpdateCheckTests(unittest.TestCase):
    def test_version_ordering(self):
        self.assertLess(parse_version_key("v0.1.0-beta.13"), parse_version_key("v0.1.0-beta.14"))
        self.assertLess(parse_version_key("v0.1.0-beta.14"), parse_version_key("v0.1.0-beta.15"))
        self.assertLess(parse_version_key("v0.1.0-beta.15"), parse_version_key("v0.1.0-rc.1"))
        self.assertLess(parse_version_key("v0.1.0-rc.1"), parse_version_key("v0.1.0"))
        self.assertTrue(is_newer_tag("v0.1.0-beta.15", "0.1.0-beta.14"))
        self.assertFalse(is_newer_tag("v0.1.0-beta.14", "0.1.0-beta.14"))
        self.assertFalse(is_newer_tag("v0.1.0-beta.13", "0.1.0-beta.14"))
        self.assertIsNone(parse_version_key("invalid"))

    def test_recomp_outdated_states(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe = root / "pluckomp-ap.exe"
            self.assertEqual(is_recomp_outdated(exe), (True, "missing_exe"))
            exe.write_bytes(b"fake")
            self.assertEqual(is_recomp_outdated(exe), (True, "missing_stamp"))
            (root / STAMP_NAME).write_text(json.dumps({"native_sha256": "deadbeef"}), encoding="utf-8")
            self.assertEqual(is_recomp_outdated(exe), (True, "hash_mismatch"))
            sig = native_build_signature()
            (root / STAMP_NAME).write_text(json.dumps({"native_sha256": sig}), encoding="utf-8")
            self.assertEqual(is_recomp_outdated(exe), (False, "ok"))


if __name__ == "__main__":
    unittest.main()
