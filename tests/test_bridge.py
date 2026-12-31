import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "client"))
from bridge import (goal_message, goal_reached, native_map_name, read_checks, write_native_catalog,
                    write_native_snapshot, write_native_treasure_items, write_snapshot)


class TestBridge(unittest.TestCase):
    def test_native_catalog_avoids_ambiguous_locations(self):
        treasures = [
            {"id": 1, "map": "Area002", "treasure_id": "UNIQUE"},
            {"id": 2, "map": "Area002", "treasure_id": "SHARED"},
            {"id": 3, "map": "Cave001/Cave001_F00.json", "treasure_id": "SHARED"},
            {"id": 4, "map": "Area003", "treasure_id": "DUP"},
            {"id": 5, "map": "Area003", "treasure_id": "DUP"},
        ]
        story = [{"id": 6, "map": "Cave001/Cave001_F00.json", "kind": "castaway"},
                 {"id": 7, "map": "Area002/day.json", "kind": "leafling"},
                 {"id": 8, "map": "Area002/day.json", "kind": "castaway"}]
        self.assertEqual(native_map_name("Cave001/Cave001_F00.json"), "CAVE001_F00")
        self.assertEqual(native_map_name("Area002/day.json"), "AREA002")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "locations.native"
            write_native_catalog(path, {"seed": "test", "team": 0, "slot": 1},
                                 {"treasures": treasures, "story_markers": story}, treasures, story)
            rows = path.read_text(encoding="utf-8").splitlines()[2:]
            self.assertEqual(set(rows), {"T * UNIQUE 1", "T AREA002 SHARED 2",
                                         "T CAVE001_F00 SHARED 3", "R CAVE001_F00 * 6"})

    def test_goal_conditions(self):
        received = [SimpleNamespace(item=10), SimpleNamespace(item=10), SimpleNamespace(item=20)]
        self.assertTrue(goal_reached({"type": "treasure_hunt", "token_id": 10, "required": 2}, received))
        self.assertFalse(goal_reached({"type": "treasure_hunt", "token_id": 10, "required": 3}, received))
        self.assertTrue(goal_reached({"type": "unlock_areas", "item_ids": [10, 20]}, received))
        self.assertTrue(goal_reached({"type": "unlock_areas", "item_ids": [10, 20, 30], "required": 2}, received))
        self.assertFalse(goal_reached({"type": "unlock_areas", "item_ids": [10, 20, 30], "required": 3}, received))
        self.assertFalse(goal_reached({"type": "unlock_areas", "item_ids": [30]}, received))
        self.assertTrue(goal_reached({"type": "progressive_areas", "item_id": 10, "required": 2}, received))
        self.assertFalse(goal_reached({"type": "progressive_areas", "item_id": 10, "required": 3}, received))
        self.assertTrue(goal_reached({"type": "expand_field", "item_id": 10, "required": 2}, received))
        self.assertFalse(goal_reached({"type": "rescue_olimar"}, received))
        self.assertFalse(goal_reached({"type": "olimar_shipwreck"}, received))
        self.assertFalse(goal_reached({"type": "defeat_louie"}, received))

    def test_goal_messages_all_six_goals(self):
        self.assertIn("5 tesoros", goal_message({"type": "treasure_hunt", "required": 5}))
        self.assertIn("3 áreas", goal_message({"type": "unlock_areas", "item_ids": [1, 2, 3]}))
        self.assertIn("2 de las 4 áreas", goal_message({"type": "unlock_areas", "item_ids": [1, 2, 3, 4], "required": 2}).replace("\r\n", " "))
        self.assertIn("8 Flarlic", goal_message({"type": "expand_field"}))
        self.assertIn("Olimar", goal_message({"type": "rescue_olimar"}))
        self.assertIn("odisea", goal_message({"type": "olimar_shipwreck"}))
        self.assertIn("Louie", goal_message({"type": "defeat_louie"}))
        self.assertIn("5 Treasure Tokens", goal_message({"type": "treasure_hunt", "required": 5}, lang="en"))
        self.assertIn("2 of 4 areas", goal_message({"type": "unlock_areas", "item_ids": [1, 2, 3, 4], "required": 2}, lang="en").replace("\r\n", " "))
        self.assertIn("8 Flarlic", goal_message({"type": "expand_field"}, lang="en"))
        self.assertIn("Shipwreck Tale", goal_message({"type": "olimar_shipwreck"}, lang="en").replace("\r\n", " "))
        self.assertIn("Louie", goal_message({"type": "defeat_louie"}, lang="en"))

    def test_native_catalog_exports_creaturesanity(self):
        world_checks = {
            9001: {"category": "encounters", "map": "Cave001/Cave001_F01.json"},
            9002: {"category": "encounters", "map": "Area002/day.json", "position": {"x": -164.0, "y": 2382.5, "z": 86.5}},
            9003: {"category": "discovery", "map": "Area002/day.json"},
        }
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "locations.native"
            write_native_catalog(
                path,
                {"seed": "test", "team": 0, "slot": 1},
                {"treasures": [], "story_markers": [], "world_check_ids": [9001, 9002, 9003]},
                [],
                [],
                world_checks_by_id=world_checks,
            )
            rows = path.read_text(encoding="utf-8").splitlines()[2:]
            self.assertEqual(set(rows), {"C CAVE001_F01 * 9001", "C AREA002 * 9002 -164.0 2382.5"})

    def test_native_treasure_items_three_columns(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "treasure-items.native"
            write_native_treasure_items(path)
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[0], "P4TR1")
            self.assertGreater(len(lines), 100)
            for row in lines[1:20]:
                parts = row.split(" ")
                self.assertEqual(len(parts), 3)
                self.assertTrue(parts[0].isdigit())
                self.assertTrue(parts[1].isupper() or "_" in parts[1])
                self.assertTrue(parts[2].isdigit())

    def test_native_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "items.native"
            write_native_snapshot(path, {"session": {"seed": "test", "team": 0, "slot": 1},
                                         "items": [{"index": 0, "item": 42, "location": 10,
                                                    "player": 1, "flags": 0}]})
            self.assertEqual(path.read_bytes(), b'P4AP1\n{"seed":"test","team":0,"slot":1}\n0 42 10 1 0\n')

    def test_round_trip_and_session_isolation(self):
        session = {"seed": "example", "team": 0, "slot": 1}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "checks.json"
            write_snapshot(path, {"schema_version": 1, "session": session,
                                  "checked_locations": [10, 10], "goal": True})
            self.assertEqual(read_checks(path, session, {10}), ({10}, True))
            self.assertIsNone(read_checks(path, {**session, "slot": 2}, {10}))
            self.assertIsNone(read_checks(path, session, {11}))

    def test_invalid_and_missing_files(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "checks.json"
            self.assertIsNone(read_checks(path, {}, {10}))
            path.write_text("{", encoding="utf-8")
            self.assertIsNone(read_checks(path, {}, {10}))
            path.write_text(json.dumps({"schema_version": 1, "session": {},
                                        "checked_locations": [True]}), encoding="utf-8")
            self.assertIsNone(read_checks(path, {}, {1}))


if __name__ == "__main__":
    unittest.main()
