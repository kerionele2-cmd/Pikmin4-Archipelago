import ast
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORLD = ROOT / "worlds" / "pikmin4"


class TestCatalogAndExamples(unittest.TestCase):
    def test_real_castaways_json_integrity(self):
        path = WORLD / "real_castaways.json"
        self.assertTrue(path.is_file(), "real_castaways.json should exist")
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data.get("schema_version"), 1)
        codes = data.get("codes", {})
        self.assertGreaterEqual(len(codes), 29)
        self.assertIn("SV000", codes)
        self.assertEqual(codes["SV000"]["name_en"], "Collin")
        for code, info in codes.items():
            self.assertRegex(code, r"^SV(\d{3}|Leaf)$")
            self.assertTrue(info.get("name_en"))
            self.assertTrue(info.get("name_es"))

    def test_glow_pikmin_and_night_rules_present(self):
        data_src = (WORLD / "data.py").read_text(encoding="utf-8")
        init_src = (WORLD / "__init__.py").read_text(encoding="utf-8")
        self.assertIn('"Glow Pikmin"', data_src)
        self.assertIn('"Glow Pikmin"', init_src)
        self.assertIn('mode == "night"', init_src)

    def test_creaturesanity_combat_logic_present(self):
        init_src = (WORLD / "__init__.py").read_text(encoding="utf-8")
        self.assertIn('marker["category"] == "encounters"', init_src)
        self.assertIn('"Oatchi Rush"', init_src)
        self.assertIn('"Flarlic"', init_src)
        self.assertIn('"Yellow Onion", "Blue Onion"', init_src)
        self.assertIn('"Ice Onion", "Rock Onion"', init_src)

    def test_randomize_red_onion_option_and_item(self):
        data_src = (WORLD / "data.py").read_text(encoding="utf-8")
        opt_src = (WORLD / "options.py").read_text(encoding="utf-8")
        init_src = (WORLD / "__init__.py").read_text(encoding="utf-8")
        self.assertIn('"Red Onion"', data_src)
        self.assertIn("randomize_red_onion", opt_src)
        self.assertIn("randomize_red_onion", init_src)
        self.assertIn("retainWildPikmin", init_src)

    def test_area_goal_percentage_option(self):
        opt_src = (WORLD / "options.py").read_text(encoding="utf-8")
        init_src = (WORLD / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("area_goal_percentage", opt_src)
        self.assertIn("goal_area_count", init_src)

    def test_all_six_goals_defined_in_options(self):
        src = (WORLD / "options.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        goal_cls = next(
            node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "Goal"
        )
        options = {}
        for stmt in goal_cls.body:
            if isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.Constant):
                for target in stmt.targets:
                    if isinstance(target, ast.Name) and target.id.startswith("option_"):
                        options[target.id] = stmt.value.value
        self.assertEqual(options, {
            "option_treasure_hunt": 0,
            "option_unlock_areas": 1,
            "option_expand_field": 2,
            "option_rescue_olimar": 3,
            "option_olimar_shipwreck": 4,
            "option_defeat_louie": 5,
        })

    def test_example_yamls_present(self):
        for name in ("Pikmin4.yaml", "keiron-test.yaml"):
            path = ROOT / "examples" / name
            self.assertTrue(path.is_file(), f"Missing examples/{name}")
            text = path.read_text(encoding="utf-8")
            self.assertIn("game: Pikmin 4", text)
            self.assertIn("include_night:", text)
            self.assertIn("creaturesanity:", text)


if __name__ == "__main__":
    unittest.main()
