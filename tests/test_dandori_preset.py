import json
from pathlib import Path
import unittest

from tools.dandori_preset import DEFAULTS, validate, yaml_options


class TestDandoriPreset(unittest.TestCase):
    def test_defaults_and_validation(self):
        self.assertGreater(len(DEFAULTS), 44)
        self.assertEqual(validate({}), DEFAULTS)
        self.assertEqual(validate({"randIntFunction": "lowWeighted", "randMaterialPiles": -5})["randMaterialPiles"], -5)
        with self.assertRaises(ValueError):
            validate({"creatureDropChance": 101})
        with self.assertRaises(ValueError):
            validate({"randCreatures": 1})
        self.assertEqual(yaml_options({"randIntFunction": "lowWeighted"})["dandori_rand_int_function"], "low_weighted")

    def test_packaged_schema_matches_preset(self):
        path = Path(__file__).resolve().parents[1] / "worlds/pikmin4/dandori_options.json"
        schema = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual({row["key"]: row["default"] for row in schema}, DEFAULTS)
        self.assertEqual({row["option"] for row in schema}, set(yaml_options({})) - {"dandori_preset"})

    def test_world_manifest_uses_ap_container_version(self):
        path = Path(__file__).resolve().parents[1] / "worlds/pikmin4/archipelago.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["compatible_version"], 7)
        self.assertEqual(manifest["version"], 7)

    def test_discovery_ids_are_unique(self):
        root = Path(__file__).resolve().parents[1] / "worlds/pikmin4"
        markers = json.loads((root / "exploration_catalog.json").read_text(encoding="utf-8"))["markers"]
        ids = {marker["id"] for marker in markers}
        self.assertEqual(len(ids), len(markers))
        self.assertEqual({m["kind"] for m in markers}, {"entrances", "wild", "routes", "materials"})
