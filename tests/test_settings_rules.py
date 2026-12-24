import unittest
from tools.dandori_preset import DEFAULTS
from tools.dandori_rules import availability, prepare_settings, warnings, runner_settings, CREATURE_NAMES


class TestSettingsRules(unittest.TestCase):
    def test_statistics_and_weights(self):
        values = DEFAULTS | {"healthMultiplierMin": 50, "healthMultiplierMax": 150,
                             "creatureWeights": {CREATURE_NAMES[0]: 0}}
        effective = runner_settings(prepare_settings(values, DEFAULTS))
        self.assertEqual(effective["healthMultiplier"], [50, 150])
        self.assertEqual(effective["weights"], {CREATURE_NAMES[0]: 0})
        with self.assertRaises(ValueError):
            prepare_settings(DEFAULTS | {"healthMultiplierMin": 150, "healthMultiplierMax": 50}, DEFAULTS)
        with self.assertRaises(ValueError):
            prepare_settings(DEFAULTS | {"creatureWeights": dict.fromkeys(CREATURE_NAMES, 0)}, DEFAULTS)
        with self.assertRaises(ValueError):
            prepare_settings(DEFAULTS | {"creatureWeights": {"UnknownCreature": 1}}, DEFAULTS)
    def test_portals_and_objects_disabled(self):
        values = DEFAULTS | {"randPortals": False, "randObjects": False}
        inactive = availability(values)
        for key in ("randOverworldOnly", "randDisabled", "retainExits", "forceCaves",
                    "allObjectsDrop", "objectDropChance", "gatesDrop"):
            self.assertIn(key, inactive)
        effective = prepare_settings(values, DEFAULTS)
        self.assertFalse(effective["forceCaves"])
        self.assertFalse(effective["allObjectsDrop"])
        self.assertTrue(values["allObjectsDrop"])

    def test_numeric_limits(self):
        for key in ("randGenerateNumLimit", "randBossGenerateNumLimit", "dropLimitMax", "randMaxDrops"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                prepare_settings(DEFAULTS | {key: 0}, DEFAULTS)
        prepare_settings(DEFAULTS | {"randGenerateNums": False, "randGenerateNumLimit": 0}, DEFAULTS)
        with self.assertRaises(ValueError):
            prepare_settings(DEFAULTS | {"startingFlarlics": 9}, DEFAULTS)

    def test_boss_precedence_and_warnings(self):
        values = DEFAULTS | {"allBosses": True, "forceCaves": True, "gatesDrop": True}
        self.assertIn("retainBosses", availability(values))
        self.assertEqual(len(warnings(values, True)), 4)
