import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
DATA_PY = ROOT / "worlds" / "pikmin4" / "data.py"
INIT_PY = ROOT / "worlds" / "pikmin4" / "__init__.py"


class TestFillerItems(unittest.TestCase):
    def test_filler_packs_and_ids_are_unique(self):
        src = DATA_PY.read_text(encoding="utf-8")
        tree = ast.parse(src)
        filler_items = None
        filler_weights = None
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == "FILLER_ITEMS":
                        filler_items = ast.literal_eval(node.value)
                    if isinstance(target, ast.Name) and target.id == "FILLER_ITEM_WEIGHTS":
                        filler_weights = ast.literal_eval(node.value)
        self.assertIsNotNone(filler_items)
        self.assertIsNotNone(filler_weights)
        self.assertEqual(len(filler_items), len(filler_weights))
        self.assertIn("Raw Material x10", filler_items)
        self.assertIn("Bomb Rock", filler_items)
        self.assertIn("Ultra-Spicy Spray", filler_items)
        self.assertEqual(len(set(filler_items)), len(filler_items))
        self.assertIn('FILLER = "Supply Cache"', src)
        self.assertIn("ITEM_BASE + 0x400 + _filler_idx", src)

    def test_create_items_has_no_duplicate_sparklium_loop(self):
        src = INIT_PY.read_text(encoding="utf-8")
        start = src.index("def create_items(self)")
        end = src.index("def set_rules(self)")
        body = src[start:end]
        self.assertNotIn("menu.locations.append", body)
        self.assertIn("self.get_filler_item_name()", body)


if __name__ == "__main__":
    unittest.main()
