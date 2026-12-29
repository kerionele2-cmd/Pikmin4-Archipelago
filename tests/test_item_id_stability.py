import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_PY = ROOT / "worlds" / "pikmin4" / "data.py"


class TestItemIdStability(unittest.TestCase):
    def test_story_items_order_and_red_onion_appended(self):
        src = DATA_PY.read_text(encoding="utf-8")
        tree = ast.parse(src)
        onion_types = None
        story_tail = None
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == "ONION_TYPES":
                        onion_types = ast.literal_eval(node.value)
                    if isinstance(target, ast.Name) and target.id == "STORY_ITEMS":
                        if isinstance(node.value, ast.BinOp) and isinstance(node.value.right, ast.Tuple):
                            story_tail = tuple(elt.value for elt in node.value.right.elts)
        self.assertEqual(onion_types, ("Yellow", "Blue", "Ice", "Rock", "Wing", "White", "Purple"))
        self.assertEqual(
            story_tail,
            (
                "Flarlic",
                "Russ Rescued",
                "Dingo Rescued",
                "Yonny Rescued",
                "Leafling Rescued",
                "Oatchi Rush",
                "Glow Pikmin",
                "Red Onion",
                "Oatchi Ride",
                "Progressive Oatchi",
            ),
        )


if __name__ == "__main__":
    unittest.main()
