import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "client"))

from standalone_client import StandaloneAPClient, normalize_server_urls  # noqa: E402


class TestStandaloneClient(unittest.TestCase):
    def test_normalize_server_urls(self):
        self.assertEqual(normalize_server_urls("archipelago.gg:38281"), ["wss://archipelago.gg:38281", "ws://archipelago.gg:38281"])
        self.assertEqual(normalize_server_urls("localhost:38281"), ["ws://localhost:38281", "wss://localhost:38281"])
        self.assertEqual(normalize_server_urls("wss://custom.host:1234"), ["wss://custom.host:1234"])

    def test_protocol_packets_and_bridge_outputs(self):
        with tempfile.TemporaryDirectory() as folder:
            bridge = Path(folder)
            client = StandaloneAPClient("localhost:38281", "Tester", bridge)
            client._handle_packet({"cmd": "RoomInfo", "seed_name": "seed-123"})
            client._handle_packet({
                "cmd": "Connected",
                "team": 0,
                "slot": 1,
                "slot_data": {"schema_version": 1, "goal": {"type": "expand_field", "item_id": 0x504B4207, "required": 8}, "story_components": {"randomize_red_onion": True, "oatchi_logic": True}},
                "checked_locations": [],
                "missing_locations": [0x504B4100],
                "players": [{"slot": 1, "alias": "Tester"}],
            })
            client._handle_packet({
                "cmd": "ReceivedItems",
                "index": 0,
                "items": [{"item": 0x504B4207, "location": 0x504B4100, "player": 1, "flags": 1}],
            })
            outgoing = client._flush_bridge_outputs()
            self.assertEqual(outgoing, [])
            self.assertTrue((bridge / "items.native").is_file())
            self.assertTrue((bridge / "notifications.native").is_file())
            self.assertTrue((bridge / "onion-mode.native").is_file())
            self.assertIn("P4OM1\n1", (bridge / "onion-mode.native").read_text(encoding="utf-8"))
            self.assertTrue((bridge / "oatchi-mode.native").is_file())
            self.assertIn("P4OT1\n1", (bridge / "oatchi-mode.native").read_text(encoding="utf-8"))
            self.assertTrue((bridge / "tracker.json").is_file())


if __name__ == "__main__":
    unittest.main()
