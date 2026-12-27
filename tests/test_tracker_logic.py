import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.tracker_logic import (  # noqa: E402
    KEY_ITEM_BADGES,
    evaluate_location,
    field_cap_from_counts,
    format_map_label,
    inventory_counts,
    match_map_for_level,
    parse_current_level,
    tracker_stats,
)


class TestTrackerLogic(unittest.TestCase):
    def test_area_passes_individual_and_progressive(self):
        comps = {"onion_logic": False, "flarlic_logic": False, "oatchi_logic": False, "rescue_logic": False}
        self.assertEqual(
            evaluate_location("Sun-Speckled Terrace - Foo", "Tesoros", False, {}, story_components=comps),
            ("accessible", []),
        )
        state, missing = evaluate_location("Serene Shores - Foo", "Tesoros", False, {}, story_components=comps)
        self.assertEqual(state, "blocked")
        self.assertIn("Serene Shores Pass", missing)
        self.assertEqual(
            evaluate_location(
                "Serene Shores - Foo", "Tesoros", False, {"Serene Shores Pass": 1}, story_components=comps
            ),
            ("accessible", []),
        )
        state, missing = evaluate_location(
            "Serene Shores - Foo", "Tesoros", False, {"Progressive Area Pass": 1},
            goal={"type": "progressive_areas"}, story_components=comps,
        )
        self.assertEqual(state, "blocked")
        self.assertTrue(any("Progressive Area Pass" in m for m in missing))
        self.assertEqual(
            evaluate_location(
                "Serene Shores - Foo", "Tesoros", False, {"Progressive Area Pass": 2},
                goal={"type": "progressive_areas"}, story_components=comps,
            ),
            ("accessible", []),
        )

    def test_night_expedition_requires_rescues_and_glow(self):
        state, missing = evaluate_location("Night Expedition - Ancient Arches", "Historia", False, {})
        self.assertEqual(state, "blocked")
        self.assertIn("Glow Pikmin", missing)
        self.assertIn("Russ Rescued", missing)
        inv = {
            "Russ Rescued": 1,
            "Dingo Rescued": 1,
            "Yonny Rescued": 1,
            "Leafling Rescued": 1,
            "Glow Pikmin": 1,
        }
        self.assertEqual(
            evaluate_location("Night Expedition - Ancient Arches", "Historia", False, inv),
            ("accessible", []),
        )

    def test_creaturesanity_combat_requirements(self):
        comps = {"oatchi_logic": True, "flarlic_logic": True, "onion_logic": True}
        state, missing = evaluate_location(
            "Serene Shores - Defeat encounter · Creature [Area003/day.json #1]",
            "Criaturas",
            False,
            {"Serene Shores Pass": 1},
            story_components=comps,
        )
        self.assertEqual(state, "blocked")
        self.assertIn("Oatchi Rush", missing)
        self.assertIn("Flarlic ×3", missing)
        self.assertIn("Yellow Onion", missing)
        self.assertIn("Blue Onion", missing)
        counts = inventory_counts([
            {"name": "Serene Shores Pass", "count": 1},
            {"name": "Oatchi Rush", "count": 1},
            {"name": "Flarlic", "count": 3},
            {"name": "Yellow Onion", "count": 1},
            {"name": "Blue Onion", "count": 1},
        ])
        self.assertEqual(
            evaluate_location(
                "Serene Shores - Defeat encounter · Creature [Area003/day.json #1]",
                "Criaturas",
                False,
                counts,
                story_components=comps,
            ),
            ("accessible", []),
        )

    def test_randomize_red_onion_blocks_encounters_without_red(self):
        comps = {"onion_logic": True, "randomize_red_onion": True, "oatchi_logic": False, "flarlic_logic": False}
        state, missing = evaluate_location(
            "Sun-Speckled Terrace - Defeat encounter · Creature [Area001/day.json #1]",
            "Criaturas",
            False,
            {},
            story_components=comps,
        )
        self.assertEqual(state, "blocked")
        self.assertIn("Red Onion", missing)
        self.assertEqual(
            evaluate_location(
                "Sun-Speckled Terrace - Defeat encounter · Creature [Area001/day.json #1]",
                "Criaturas",
                False,
                {"Red Onion": 1},
                story_components=comps,
            ),
            ("accessible", []),
        )

    def test_current_level_parsing_and_matching(self):
        self.assertEqual(parse_current_level("P4LV1\nCAVE003_F01\n"), "CAVE003_F01")
        self.assertIsNone(parse_current_level("BAD\nAREA001\n"))
        choices = [
            "Patio soleado (Area001/day)",
            "Jardín de recreo (Area002/day)",
            "Cueva 3 · Piso 1 (Cave003/Cave003_F00)",
            "Cueva 3 · Piso 2 (Cave003/Cave003_F01)",
        ]
        self.assertEqual(match_map_for_level("CAVE003_F01", choices), "Cueva 3 · Piso 2 (Cave003/Cave003_F01)")
        self.assertEqual(match_map_for_level("AREA001", choices), "Patio soleado (Area001/day)")
        self.assertIsNone(match_map_for_level("AREA999", choices))

    def test_friendly_labels_badges_and_stats(self):
        self.assertEqual(format_map_label("Area001/day"), "Patio soleado (Area001/day)")
        self.assertEqual(format_map_label("Cave003/Cave003_F00"), "Cueva 3 · Piso 1 (Cave003/Cave003_F00)")
        self.assertEqual(field_cap_from_counts({}), 20)
        self.assertEqual(field_cap_from_counts({"Flarlic": 3}), 50)
        self.assertEqual(field_cap_from_counts({"Flarlic": 99}), 100)
        self.assertEqual(len(KEY_ITEM_BADGES), 14)
        sample = [
            (1, "A", False, "Tesoros", "accessible", []),
            (2, "B", False, "Criaturas", "blocked", ["Flarlic ×2"]),
            (3, "C", True, "Historia", "done", []),
        ]
        self.assertEqual(tracker_stats(sample), {"accessible": 1, "blocked": 1, "done": 1, "total": 3})

    def test_checked_is_always_done(self):
        self.assertEqual(
            evaluate_location("Primordial Thicket - Foo", "Tesoros", True, {}),
            ("done", []),
        )


if __name__ == "__main__":
    unittest.main()
