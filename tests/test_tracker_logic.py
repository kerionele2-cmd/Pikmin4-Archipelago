import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.i18n import AREA_NAMES  # noqa: E402
from tools.tracker_logic import (  # noqa: E402
    AREA_NAMES_ES,
    KEY_ITEM_BADGES,
    describe_location_notes,
    evaluate_location,
    field_cap_from_counts,
    format_map_label,
    inventory_counts,
    match_map_for_level,
    oatchi_tier,
    parse_current_level,
    tracker_stats,
)


class TestTrackerLogic(unittest.TestCase):
    def test_area_code_mappings_match_game_data(self):
        self.assertEqual(AREA_NAMES["en"]["AREA004"], "Giant's Hearth")
        self.assertEqual(AREA_NAMES["en"]["AREA006"], "Primordial Thicket")
        self.assertEqual(AREA_NAMES["en"]["AREA010"], "Hero's Hideaway")
        self.assertEqual(AREA_NAMES["es"]["AREA004"], "Hogar del gigante")
        self.assertEqual(AREA_NAMES["es"]["AREA006"], "Matorral primordial")
        self.assertEqual(AREA_NAMES["es"]["AREA010"], "Refugio del héroe")
        self.assertEqual(AREA_NAMES_ES["AREA004"], "Hogar del gigante")
        self.assertEqual(AREA_NAMES_ES["AREA006"], "Matorral primordial")
        self.assertEqual(AREA_NAMES_ES["AREA010"], "Refugio del héroe")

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
        # Real AP item name: Progressive Area Access
        state, missing = evaluate_location(
            "Serene Shores - Foo", "Tesoros", False, {"Progressive Area Access": 1},
            goal={"type": "progressive_areas"}, story_components=comps,
        )
        self.assertEqual(state, "blocked")
        self.assertTrue(any("Progressive Area Access" in m for m in missing))
        self.assertEqual(
            evaluate_location(
                "Serene Shores - Foo", "Tesoros", False, {"Progressive Area Access": 2},
                goal={"type": "progressive_areas"}, story_components=comps,
            ),
            ("accessible", []),
        )

    def test_progressive_oatchi_and_legacy_tiers(self):
        self.assertEqual(oatchi_tier({}), 0)
        self.assertEqual(oatchi_tier({"Progressive Oatchi": 1}), 1)
        self.assertEqual(oatchi_tier({"Progressive Oatchi": 2}), 2)
        self.assertEqual(oatchi_tier({"Progressive Oatchi": 3}), 3)
        self.assertEqual(oatchi_tier({"Oatchi Rush": 1}), 2)
        self.assertEqual(oatchi_tier({"Oatchi Ride": 1}), 3)
        comps = {"oatchi_logic": True, "flarlic_logic": False, "onion_logic": False}
        state, missing = evaluate_location(
            "Sun-Speckled Terrace - Temporal Mechanism [Area001/day.json #14]",
            "Tesoros",
            False,
            {"Progressive Oatchi": 1},
            story_components=comps,
        )
        self.assertEqual(state, "blocked")
        self.assertIn("Progressive Oatchi ×2", missing)
        self.assertEqual(
            evaluate_location(
                "Sun-Speckled Terrace - Temporal Mechanism [Area001/day.json #14]",
                "Tesoros",
                False,
                {"Progressive Oatchi": 2},
                story_components=comps,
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

    def test_creaturesanity_tier_parity_with_world(self):
        comps = {"oatchi_logic": True, "flarlic_logic": True, "onion_logic": True}
        # Tier-1 surface creature needs NO Oatchi Rush and NO Flarlic (beta.13 fix)
        self.assertEqual(
            evaluate_location(
                "Sun-Speckled Terrace - Defeat encounter · Creature [Area001/day.json #1]",
                "Criaturas",
                False,
                {},
                story_components=comps,
            ),
            ("accessible", []),
        )
        # Tier-3 Serene Shores creature requires Pass, Oatchi Rush (Progressive x2), Flarlic x2, Yellow & Blue Onions
        state, missing = evaluate_location(
            "Serene Shores - Defeat encounter · Creature [Area003/day.json #1]",
            "Criaturas",
            False,
            {"Serene Shores Pass": 1},
            story_components=comps,
        )
        self.assertEqual(state, "blocked")
        self.assertIn("Progressive Oatchi ×2", missing)
        self.assertIn("Flarlic ×2", missing)
        self.assertIn("Yellow Onion", missing)
        self.assertIn("Blue Onion", missing)
        counts = inventory_counts([
            {"name": "Serene Shores Pass", "count": 1},
            {"name": "Progressive Oatchi", "count": 2},
            {"name": "Flarlic", "count": 2},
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

    def test_cave_keys_parent_areas_and_entrance_requirements(self):
        comps = {"onion_logic": True, "rescue_logic": True, "randomize_red_onion": True}
        # Engulfed Castle (Cave014) requires Serene Shores Pass + real key name + Blue Onion (NOT Purple Onion!)
        state, missing = evaluate_location(
            "Engulfed Castle - Princess Pearl [Cave014/Cave014_F01.json #1]",
            "Tesoros",
            False,
            {},
            story_components=comps,
        )
        self.assertEqual(state, "blocked")
        self.assertIn("Serene Shores Pass", missing)
        self.assertIn("Blue Onion", missing)
        self.assertNotIn("Purple Onion", missing)
        self.assertEqual(
            evaluate_location(
                "Engulfed Castle - Princess Pearl [Cave014/Cave014_F01.json #1]",
                "Tesoros",
                False,
                {"Serene Shores Pass": 1, "Engulfed Castle Key": 1, "Blue Onion": 1},
                story_components=comps,
            ),
            ("accessible", []),
        )
        # Hectic Hollows (Cave033) requires Russ Rescued (Oatchi Jump)
        state, missing = evaluate_location(
            "Hectic Hollows - Foo [Cave033/Cave033_F00.json #1]",
            "Tesoros",
            False,
            {"Hectic Hollows Key": 1},
            story_components=comps,
        )
        self.assertEqual(state, "blocked")
        self.assertIn("Russ Rescued", missing)
        # Frozen Inferno (Cave022) requires Hero's Hideaway Pass + Red Onion + Russ Rescued (Scorch Guard)
        state, missing = evaluate_location(
            "Frozen Inferno - Foo [Cave022/Cave022_F00.json #1]",
            "Tesoros",
            False,
            {"Frozen Inferno Key": 1},
            story_components=comps,
        )
        self.assertEqual(state, "blocked")
        self.assertIn("Hero's Hideaway Pass", missing)
        self.assertIn("Red Onion", missing)
        self.assertIn("Russ Rescued", missing)

    def test_sparklium_milestone_gating(self):
        self.assertEqual(
            evaluate_location("Sparklium Milestone - 1500", "General", False, {}),
            ("accessible", []),
        )
        state, missing = evaluate_location("Sparklium Milestone - 4000", "General", False, {})
        self.assertEqual(state, "blocked")
        self.assertIn("Blossoming Arcadia Pass", missing)
        self.assertEqual(
            evaluate_location("Sparklium Milestone - 13000", "General", False, {"Giant's Hearth Pass": 1}),
            ("accessible", []),
        )

    def test_heavy_treasures_and_candypop_aware_obstacles(self):
        comps = {"onion_logic": True, "flarlic_logic": True, "oatchi_logic": True}
        # Golden Vaulting Table (w=1000) needs Purple Onion + Flarlic x8 (no Oatchi shortcut)
        state, missing = evaluate_location(
            "Primordial Thicket - Golden Vaulting Table [1]",
            "Tesoros",
            False,
            {"Primordial Thicket Pass": 1, "Progressive Oatchi": 3},
            story_components=comps,
        )
        self.assertEqual(state, "blocked")
        self.assertIn("Purple Onion", missing)
        self.assertIn("Flarlic ×8", missing)
        # Wayward Moon (w=50) allows Oatchi Adult (Progressive Oatchi >= 1) OR Flarlic x3 OR Purple Onion
        self.assertEqual(
            evaluate_location(
                "Blossoming Arcadia - Wayward Moon [1]",
                "Tesoros",
                False,
                {"Blossoming Arcadia Pass": 1, "Progressive Oatchi": 1},
                story_components=comps,
            ),
            ("accessible", []),
        )
        # Surface crystal gate needs Rock Onion; Cave010 has Rock Candypops so it does NOT!
        state, missing = evaluate_location(
            "Giant's Hearth - Resolve mechanism slot · Gate Crystal [Area004/day.json #1]",
            "Rutas y entorno",
            False,
            {"Giant's Hearth Pass": 1},
            story_components=comps,
        )
        self.assertEqual(state, "blocked")
        self.assertIn("Rock Onion", missing)
        self.assertEqual(
            evaluate_location(
                "Kingdom of Beasts - Resolve mechanism slot · Gate Crystal [Cave010/Cave010_F01.json #1]",
                "Rutas y entorno",
                False,
                {"Blossoming Arcadia Pass": 1, "Kingdom of Beasts Key": 1},
                story_components=comps,
            ),
            ("accessible", []),
        )
        # Hydro Jelly needs Ice Onion on surface; poison spout needs White Onion; swamp needs Ice or Wing
        state, missing = evaluate_location(
            "Serene Shores - Resolve object slot · Breakable Hydrojelly [Area003/day.json #1]",
            "Objetos",
            False,
            {"Serene Shores Pass": 1},
            story_components=comps,
        )
        self.assertIn("Ice Onion", missing)
        self.assertEqual(
            evaluate_location(
                "Primordial Thicket - Discover feature · Water Swamp [Area006/day.json #1]",
                "Rutas y entorno",
                False,
                {"Primordial Thicket Pass": 1, "Wing Onion": 1},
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

    def test_friendly_labels_badges_notes_and_stats(self):
        self.assertEqual(format_map_label("Area001/day"), "Patio soleado (Area001/day)")
        self.assertEqual(format_map_label("Cave003/Cave003_F00"), "Cueva 3 · Piso 1 (Cave003/Cave003_F00)")
        self.assertIn("Blue Pikmin", describe_location_notes("Engulfed Castle - Pearl [Cave014/Cave014_F01.json #1]", lang="en"))
        self.assertIn("1000", describe_location_notes("Primordial Thicket - Golden Vaulting Table [1]", lang="es"))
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
