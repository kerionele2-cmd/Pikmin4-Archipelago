from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]
policy = runpy.run_path(str(ROOT / "worlds/pikmin4/check_policy.py"))["automatic_checks"]
defaults = {row[0]: row[2] for group in __import__("tools.dandori_preset", fromlist=["GROUPS"]).GROUPS.values()
            for row in group}


class TestCheckPolicy(unittest.TestCase):
    def test_defaults_include_categories(self):
        self.assertTrue(all(policy(defaults).values()))

    def test_disabled_categories(self):
        settings = defaults | {key: False for key in (
            "randCreatures", "randEnemyDrops", "randObjects", "randObjectDrops", "randPortals",
            "randDisabled", "randStartingOnion", "randAllOnions")}
        settings["randMaterialPiles"] = 0
        self.assertFalse(any(policy(settings).values()))

    def test_portals_only(self):
        settings = defaults | {key: False for key in (
            "randCreatures", "randEnemyDrops", "randObjects", "randObjectDrops",
            "randDisabled", "randStartingOnion", "randAllOnions")}
        settings.update(randPortals=True, randMaterialPiles=0)
        result = policy(settings)
        self.assertTrue(result["mechanism_checks"])
        self.assertTrue(result["exploration_checks"])
        self.assertFalse(result["encounter_checks"])
        self.assertFalse(result["discovery_checks"])
