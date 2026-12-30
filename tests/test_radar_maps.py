import unittest

from tools.radar_maps import extract_scene_code, world_to_radar_uv
from tools.tracker_logic import parse_player_pos


class TestRadarMaps(unittest.TestCase):
    def test_extract_scene_code_surface(self):
        self.assertEqual(extract_scene_code("Sun-Speckled Terrace (Area001/day)"), "Area001")
        self.assertEqual(extract_scene_code("Blossoming Arcadia (Area002/olimar)"), "Area002")
        self.assertEqual(extract_scene_code("Area500/day"), "Area500")
        self.assertEqual(extract_scene_code("Giant's Hearth (Area006)"), "Area006")

    def test_extract_scene_code_caves(self):
        self.assertEqual(extract_scene_code("Cave 3 · Floor 2 (Cave003/Cave003_F01)"), "Cave003_F01")
        self.assertEqual(extract_scene_code("CaveESP000_F01"), "CaveESP000_F01")
        self.assertEqual(extract_scene_code("Unknown"), None)

    def test_world_to_radar_uv_orientation(self):
        self.assertEqual(world_to_radar_uv(0, 0, 12000), (0.5, 0.5))
        # +X is North (v < 0.5), +Y is East (u > 0.5)
        u, v = world_to_radar_uv(3000, 3000, 12000)
        self.assertAlmostEqual(u, 0.75)
        self.assertAlmostEqual(v, 0.25)
        u2, v2 = world_to_radar_uv(1000, 2000, 10000, offset_x=1000, offset_y=2000)
        self.assertAlmostEqual(u2, 0.5)
        self.assertAlmostEqual(v2, 0.5)

    def test_parse_player_pos(self):
        self.assertEqual(
            parse_player_pos("P4POS1\nAREA001\n123.45 -678.90 12.0\n"),
            ("AREA001", 123.45, -678.90, 12.0),
        )
        self.assertEqual(parse_player_pos("P4POS1\nCAVE002_F01\n10 20\n"), ("CAVE002_F01", 10.0, 20.0, 0.0))
        self.assertIsNone(parse_player_pos("BAD\nAREA001\n1 2 3\n"))
        self.assertIsNone(parse_player_pos("P4POS1\nAREA001\nnope nope\n"))


if __name__ == "__main__":
    unittest.main()
