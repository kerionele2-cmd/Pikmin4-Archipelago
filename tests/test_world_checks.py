import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / "worlds/pikmin4"


class TestWorldChecks(unittest.TestCase):
    def test_catalog(self):
        markers = json.loads((ROOT / "world_checks.json").read_text(encoding="utf-8"))["markers"]
        ids = {m["id"] for m in markers}
        self.assertEqual(len(ids), len(markers))
        self.assertEqual({m["category"] for m in markers},
                         {"encounters", "breakables", "mechanisms", "discoveries"})
        self.assertTrue(all(set(m["position"]) >= {"x", "y", "z"} for m in markers))
        self.assertTrue(all(m["mode"] in {"day", "night", "olimar", "cave", "command_post"} for m in markers))
        for file, key in (("treasures.json", "treasures"), ("treasure_candidates.json", "treasures"),
                          ("story_catalog.json", "markers"), ("exploration_catalog.json", "markers")):
            previous = json.loads((ROOT / file).read_text(encoding="utf-8"))[key]
            self.assertFalse(ids & {m["id"] for m in previous}, file)


if __name__ == "__main__":
    unittest.main()
