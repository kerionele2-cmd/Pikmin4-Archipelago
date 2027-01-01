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
    def test_native_catalog_exports_all_locations(self):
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
            self.assertEqual(
                set(rows),
                {
                    "T * UNIQUE 1",
                    "T AREA002 SHARED 2",
                    "T CAVE001_F00 SHARED 3",
                    "T AREA003 DUP 4",
                    "T AREA003 DUP 5",
                    "R CAVE001_F00 * 6",
                    "R AREA002 * 7",
                    "R AREA002 * 8",
                },
            )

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

    def test_native_catalog_exports_world_checks(self):
        world_checks = {
            9001: {"category": "encounters", "map": "Cave001/Cave001_F01.json"},
            9002: {"category": "encounters", "map": "Area002/day.json", "position": {"x": -164.0, "y": 2382.5, "z": 86.5}},
            9003: {"category": "breakables", "map": "Area002/day.json", "type": "breakable-pot", "position": {"x": 100.0, "y": 200.0}},
            9004: {"category": "mechanisms", "map": "Area002/day.json", "type": "gate-dirt", "position": {"x": 300.0, "y": 400.0}},
            9005: {"category": "discoveries", "map": "Area002/day.json", "type": "water-water", "position": {"x": -295.0, "y": 2580.0}},
            9006: {"category": "unknown", "map": "Area002/day.json"},
        }
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "locations.native"
            write_native_catalog(
                path,
                {"seed": "test", "team": 0, "slot": 1},
                {"treasures": [], "story_markers": [], "world_check_ids": [9001, 9002, 9003, 9004, 9005, 9006]},
                [],
                [],
                world_checks_by_id=world_checks,
            )
            rows = path.read_text(encoding="utf-8").splitlines()[2:]
            self.assertEqual(
                set(rows),
                {
                    "C CAVE001_F01 * 9001",
                    "C AREA002 * 9002 -164.0 2382.5",
                    "B AREA002 breakable-pot 9003 100.0 200.0",
                    "M AREA002 gate-dirt 9004 300.0 400.0",
                    "D AREA002 water-water 9005 -295.0 2580.0",
                },
            )

    def test_native_catalog_exports_duplicate_treasures_and_multi_rescues(self):
        all_treasures = [
            {"id": 1001, "map": "Area002", "treasure_id": "OTACHERRY", "position": {"x": 1842.0, "y": 491.0}},
            {"id": 1002, "map": "Area002", "treasure_id": "OTACHERRY", "position": {"x": 1783.0, "y": 617.0}},
            {"id": 1003, "map": "Area002", "treasure_id": "OTABOAT", "position": {"x": -1706.8, "y": 272.9}},
        ]
        all_story = [
            {"id": 2001, "map": "Area002/day.json", "kind": "leafling", "position": {"x": 743.2, "y": 641.2}},
            {"id": 2002, "map": "Area002/day.json", "kind": "leafling", "position": {"x": 2950.9, "y": 131.4}},
            {"id": 2003, "map": "Cave001/Cave001_F00.json", "kind": "castaway"},
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "locations.native"
            write_native_catalog(
                path,
                {"seed": "test", "team": 0, "slot": 1},
                {"treasures": all_treasures, "story_markers": all_story},
                all_treasures,
                all_story,
            )
            rows = path.read_text(encoding="utf-8").splitlines()[2:]
            self.assertEqual(
                set(rows),
                {
                    "T AREA002 OTACHERRY 1001 1842.0 491.0",
                    "T AREA002 OTACHERRY 1002 1783.0 617.0",
                    "T * OTABOAT 1003",
                    "R AREA002 * 2001 743.2 641.2",
                    "R AREA002 * 2002 2950.9 131.4",
                    "R CAVE001_F00 * 2003",
                },
            )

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
