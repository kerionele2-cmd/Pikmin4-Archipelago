"""Dependencies shared by the launcher and the AP world."""
import re

CREATURE_NAMES = ('ActorSpawner', 'Amembo', 'Arikui', 'Awadako', 'Baby', 'BabyCrow', 'BigChappy', 'BigFireTank', 'BigFrog', 'BigEgg', 'BigIceTank', 'BigKingChappy', 'BigUjinko', 'BikkuriGiku', 'BikkuriKinoko', 'Billy', 'BokeNameko', 'Chappy', 'DamagumoCannon', 'Demejako', 'DiscoDamagumo', 'Dodoro', 'DodoroEgg', 'DokuNameko', 'Dorombo', 'Egg', 'ElecMushi', 'ElecOtakara', 'ElecSenbei', 'FireChappy', 'FireOtakara', 'FireTank', 'Frog', 'Futakuchi', 'FutakuchiAdult', 'GasKogane', 'GasOtakara', 'HageDamagumo', 'Hambo', 'Hanachirashi', 'Hari', 'Hariuo', 'IceChappy', 'IceFrog', 'IceKochappy', 'IceMar', 'IceOtakara', 'IceSenbei', 'IceTank', 'Iwakko', 'Kaburi', 'Kajiokoshi', 'Kanitama', 'KareHambo', 'Kemekuji', 'KingChappy', 'KinoKajiokoshi', 'KinoKochappy', 'Kochappy', 'Kogane', 'Kogani', 'KumaChappy', 'KumaKochappy', 'Kurage', 'Kurione', 'Mar', 'MarigumoNet', 'MarigumoNet_Low', 'MaroFrog', 'MiniMochi', 'MitsuMochi', 'Miulin', 'Namazu', 'NightBaby', 'NightChappy', 'NightFireChappy', 'NightFrog', 'NightKaburi', 'NightKareHambo', 'NightKochappy', 'NightMar', 'NightTobiKaburi', 'NightTobinko', 'NiseBoss', 'NiseZako', 'Nomi', 'NumaSuitori', 'OoKogane', 'OoKurage', 'OoPanModoki', 'Otama', 'PanModoki', 'Patroller', 'RedShijimi', 'Rusher', 'Sakadachi', 'Sarai', 'Shako', 'Shippo', 'ShippoZako', 'SnakeCrow', 'Suitori', 'TamagoMushi', 'TenKochappy', 'TentenChappy', 'ThrowEater', 'TobiKaburi', 'Tobinko', 'Tobiuo', 'UjinkoA', 'UjinkoB', 'WaterOtakara', 'WaterTank', 'WhiteShijimi', 'YakiSenbei', 'Yamashinju', 'YellowShijimi', 'YukiFutakuchi', 'YukiFutakuchiAdult', 'Yukimushi')

BOSS_NAMES = ('BigFrog', 'BigKingChappy', 'BokeNameko', 'DamagumoCannon', 'Demejako', 'DiscoDamagumo', 'Dodoro', 'DodoroEgg', 'DokuNameko', 'FutakuchiAdult', 'HageDamagumo', 'Hari', 'KingChappy', 'Mar', 'MitsuMochi', 'NiseBoss', 'OoPanModoki', 'Sakadachi', 'Shippo', 'SnakeCrow', 'YukiFutakuchiAdult', 'Yukimushi')
NIGHT_NAMES = ('Arikui', 'Baby', 'BigChappy', 'BigKingChappy', 'Chappy', 'Dodoro', 'DodoroEgg', 'HageDamagumo', 'IceChappy', 'IceKochappy', 'IceMar', 'Kajiokoshi', 'KareHambo', 'Kemekuji', 'KingChappy', 'KinoKajiokoshi', 'KinoKochappy', 'Kochappy', 'KumaChappy', 'KumaKochappy', 'Namazu', 'NightBaby', 'NightChappy', 'NightFireChappy', 'NightFrog', 'NightKaburi', 'NightKareHambo', 'NightKochappy', 'NightMar', 'NightTobiKaburi', 'NightTobinko', 'Rusher', 'TenKochappy', 'TentenChappy', 'UjinkoB')

STAT_RANGES = {
    "creatureWeightMultiplier": "Creature weight",
    "healthMultiplier": "Creature health",
    "creatureSparkliumMultiplier": "Creature Sparklium",
    "treasureWeightMultiplier": "Treasure weight",
    "sproutMultiplier": "Sprout yield",
    "shopMultiplier": "Shop prices",
    "shopUnlockMultiplier": "Shop unlock requirements",
    "freezeMultiplier": "Freeze buildup",
    "freezeDamageMultiplier": "Freeze damage",
    "purpleDirectHitMultiplier": "Purple direct hit",
    "poisonDamageMultiplier": "Poison damage",
}


def runner_settings(values):
    """Translate the AP's scalar bounds to the map generator's ranges."""
    result = dict(values)
    for key in STAT_RANGES:
        result[key] = [result.pop(key + "Min"), result.pop(key + "Max")]
    result["weights"] = result.pop("creatureWeights", {})
    return result


def availability(values):
    """Return explanations for settings whose parents are inactive."""
    reasons = {}

    def enabled(key):
        return bool(values.get(key)) and key not in reasons

    def require(keys, parents, reason):
        if not any(enabled(parent) for parent in parents):
            for key in keys:
                reasons[key] = reason

    require(("randOverworldOnly", "randDisabled", "retainExits"), ("randPortals",),
            "Enable Randomize Portals to use this setting.")
    require(("forceCaves", "objectsLfL", "hazardsLfL", "excludeGates", "gatesDrop",
             "randObjectDrops", "allObjectsDrop", "objectsKeepGenerateNum", "randMaterialPiles"),
            ("randObjects",), "Enable Randomize Objects to use this setting.")
    require(("objectDropChance",), ("allObjectsDrop",),
            "Enable All Objects Drop to use this setting.")
    require(("retainOSTOnions",), ("randAllOnions",),
            "Enable Randomize Other Onions to use this setting.")
    changes = ("randCreatures", "randObjects")
    require(("randEnemyDrops", "allCreaturesDrop", "randGenerateNums", "randBossGenerateNums",
             "retainSpawners", "retainNonBosses", "retainBosses", "allBosses",
             "retainWildPikmin", "bossesCanDrop", "noOverworldSnowfake",
             "asInfiniteChance", "asLimit", "asIntervalLimit"), changes,
            "Enable Randomize Creatures or Objects to use this setting.")
    require(("creatureDropChance",), ("allCreaturesDrop",),
            "Enable All Creatures Drop to use this setting.")
    require(("randGenerateNumLimit",), ("randGenerateNums",),
            "Enable Randomize Spawn Counts to use this limit.")
    require(("randBossGenerateNumLimit",), ("randBossGenerateNums",),
            "Enable Randomize Boss Counts to use this limit.")
    require(("bossDropChance",), ("bossesCanDrop",),
            "Enable Allow Bosses in Drops to use this chance.")
    if enabled("allBosses"):
        reasons["retainNonBosses"] = "Ignored when Bosses Only is enabled."
        reasons["retainBosses"] = "Ignored when Bosses Only is enabled."
    return reasons


def prepare_settings(values, defaults):
    """Apply inactive settings and validate active numeric bounds."""
    result = dict(values)
    inactive = availability(result)
    for key in inactive:
        result[key] = False if type(defaults[key]) is bool else defaults[key]
    positive = ("randGenerateNumLimit", "randBossGenerateNumLimit", "asLimit", "asIntervalLimit",
                "randMaxDrops", "dropLimitMax")
    for key in positive:
        if key not in inactive and result[key] < 1:
            raise ValueError(f"{key} must be at least 1.")
    if not 0 <= result["startingFlarlics"] <= 8:
        raise ValueError("startingFlarlics must be between 0 and 8.")
    for key, label in STAT_RANGES.items():
        low, high = result[key + "Min"], result[key + "Max"]
        if not 0 <= low <= high <= 200:
            raise ValueError(f"{label} requires bounds between 0 and 200, min <= max.")
    weights = result["creatureWeights"]
    if not isinstance(weights, dict) or any(
        not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", key)
        or type(value) is not int or not 0 <= value <= 100
        for key, value in weights.items()
    ):
        raise ValueError("Creature weights require internal names and integer values from 0 to 100.")
    if any(key not in CREATURE_NAMES for key in weights):
        raise ValueError("Unknown creature names in weights.")
    if not any(weights.get(key, 1) for key in CREATURE_NAMES):
        raise ValueError("At least one creature must have a positive weight.")
    if result["randCreatures"] and (result["allBosses"] or result["retainBosses"]):
        if not any(weights.get(key, 1) for key in BOSS_NAMES):
            raise ValueError("Boss settings require at least one boss with a positive weight.")
    if result["randomiseNight"] and (result["randCreatures"] or result["randObjects"]):
        if not any(weights.get(key, 1) for key in NIGHT_NAMES):
            raise ValueError("Night expeditions require at least one night creature with a positive weight.")
    return result


def warnings(values, story_logic):
    messages = []
    if values["randPortals"]:
        messages.append("Random portals can break AP logic routes.")
    if values["randDisabled"]:
        messages.append("Shuffling allowed cave Pikmin can softlock routes.")
    if values["forceCaves"]:
        messages.append("Forced cave object changes can softlock routes.")
    if values["gatesDrop"]:
        messages.append("Gate drops may cause generator glitches.")
    try:
        starting_flarlics = int(values["startingFlarlics"])
    except (ValueError, TypeError):
        starting_flarlics = 0
    if story_logic and (values["randStartingOnion"] or values["randAllOnions"] or starting_flarlics > 0):
        messages.append("Random starting Onions or Flarlic may conflict with AP progression.")
    return messages
