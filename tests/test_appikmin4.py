import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from tools.ap_patch import expected_world_version, load_appikmin4
from tools.launcher_gui import _parse_semver, read_appikmin4_meta, read_appikmin4_version


class TestAppikmin4(unittest.TestCase):
    def _write(self, folder: Path, payload: dict) -> Path:
        path = folder / "AP_Test.appikmin4"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_valid_manifest(self):
        version = expected_world_version()
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(Path(tmp), {
                "schema_version": 1,
                "game": "Pikmin 4",
                "world_version": version,
                "seed": "12345",
                "goal": {"type": "progressive_areas", "required": 1},
                "locations": [],
            })
            data = load_appikmin4(path)
            self.assertEqual(data["seed"], "12345")
            self.assertEqual(data["world_version"], version)

    def test_rejects_wrong_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(Path(tmp), {
                "schema_version": 1,
                "game": "Pikmin 4",
                "world_version": "0.0.1",
                "seed": "12345",
                "goal": {"type": "unlock_areas", "item_ids": [1]},
                "locations": [],
            })
            with self.assertRaises(ValueError):
                load_appikmin4(path)
            self.assertEqual(load_appikmin4(path, check_version=False)["world_version"], "0.0.1")

    def test_valid_zip_container(self):
        version = expected_world_version()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "P1_Test.appikmin4"
            with zipfile.ZipFile(path, "w") as zf:
                zf.writestr("archipelago.json", json.dumps({
                    "game": "Pikmin 4",
                    "patch_file_ending": ".appikmin4",
                    "player": 1,
                    "player_name": "WebTester",
                    "server": "archipelago.gg:12345",
                }))
                zf.writestr("patch.json", json.dumps({
                    "schema_version": 1,
                    "game": "Pikmin 4",
                    "world_version": version,
                    "seed": "99999",
                    "goal": {"type": "unlock_areas", "item_ids": [1, 2]},
                    "locations": [],
                }))
            data = load_appikmin4(path)
            self.assertEqual(data["seed"], "99999")
            self.assertEqual(data["server"], "archipelago.gg:12345")
            self.assertEqual(data["slot_name"], "WebTester")
            meta = read_appikmin4_meta(path)
            self.assertEqual(meta, {
                "server": "archipelago.gg:12345",
                "slot_name": "WebTester",
                "seed": "99999",
            })
            self.assertEqual(read_appikmin4_version(path), version)
            self.assertLess(_parse_semver("1.2.0"), _parse_semver("1.4.0"))
            self.assertGreater(_parse_semver("1.5.0"), _parse_semver("1.4.0"))
            self.assertIsNone(_parse_semver("unknown"))

    def test_rejects_wrong_game(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(Path(tmp), {
                "schema_version": 1,
                "game": "OOTRR",
                "world_version": expected_world_version(),
                "seed": "12345",
                "goal": {"type": "expand_field", "required": 8},
                "locations": [],
            })
            with self.assertRaises(ValueError):
                load_appikmin4(path)


if __name__ == "__main__":
    unittest.main()
