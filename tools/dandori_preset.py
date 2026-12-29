"""Dandori Desktop 1.9.6 randomiser settings exposed by the launcher."""
import re

try:
    from .dandori_rules import prepare_settings, STAT_RANGES
except ImportError:
    from dandori_rules import prepare_settings, STAT_RANGES

GROUPS = {
    "Creatures": (
        ("randCreatures", "Randomize enemies", True, "Replaces creatures with other creatures."),
        ("randEnemyDrops", "Randomize enemy drops", True, "Changes the items dropped by enemies."),
        ("allCreaturesDrop", "All creatures drop", True, "Adds drops to creatures that normally drop nothing."),
        ("creatureDropChance", "Creature drop chance (%)", 100, "Chance of adding a drop when enabled."),
        ("randGenerateNums", "Randomize spawn counts", True, "Varies the number of entities spawned per actor."),
        ("randGenerateNumLimit", "Spawn count limit", 4, "Maximum entities spawned per actor."),
        ("randBossGenerateNums", "Randomize boss counts", True, "Allows boss spawn counts to vary."),
        ("randBossGenerateNumLimit", "Boss count limit", 2, "Maximum bosses spawned per actor."),
        ("retainSpawners", "Retain spawners", True, "Keeps spawner actors and shuffles what they spawn."),
        ("retainNonBosses", "Separate common enemies", False, "Replaces common enemies only with common enemies."),
        ("retainBosses", "Separate bosses", True, "Replaces bosses only with other bosses."),
        ("allBosses", "Bosses only", False, "Uses bosses as candidates for all creature slots."),
        ("retainWildPikmin", "Retain wild Pikmin", True, "Keeps wild Pikmin as their original types."),
        ("bossesCanDrop", "Allow bosses in drops", True, "Includes bosses inside the drop candidate pool."),
        ("bossDropChance", "Boss drop chance (%)", 25, "Chance of picking a boss inside that pool."),
        ("noOverworldSnowfake", "No overworld Snowfake", True, "Prevents Snowfake Fluttertails from spawning outdoors."),
        ("asInfiniteChance", "Infinite spawner chance (%)", 40, "Chance a spawner becomes infinite."),
        ("asLimit", "Spawner limit", 5, "Maximum active entities from a spawner."),
        ("asIntervalLimit", "Max spawner interval", 30, "Maximum seconds between spawns."),
    ),
    "Treasures": (
        ("randTreasures", "Randomize treasures", True, "Replaces treasures with other treasures."),
        ("retainOSTOnions", "Retain Olimar onions", True, "Keeps Olimar's initial yellow and blue onions intact."),
        ("randMaterialPiles", "Extra raw materials", 0, "Max variation per material pile (-999 to 999; negative values allowed)."),
    ),
    "Objects": (
        ("randPortals", "Randomize portals", True, "Shuffles cave and area portal destinations."),
        ("randOverworldOnly", "Overworld portals only", True, "Limits portal shuffling to surface entrances."),
        ("randDisabled", "Randomize banned Pikmin", False, "Changes which Pikmin types are allowed in caves."),
        ("retainExits", "Retain exits", True, "Exits return to their matching entrance."),
        ("randObjects", "Randomize objects", True, "Shuffles non-essential map objects."),
        ("forceCaves", "Force cave object changes", False, "Includes cave objects; may affect navigation."),
        ("objectsLfL", "Objects like-for-like", True, "Preserves object category when replacing."),
        ("hazardsLfL", "Hazards like-for-like", False, "Restricts ground hazard swaps to other hazards."),
        ("excludeGates", "Exclude gates", True, "Leaves gates untouched."),
        ("gatesDrop", "Gates can drop items", False, "Allows gates to drop items; may glitch in Dandori."),
        ("randObjectDrops", "Randomize object drops", True, "Shuffles existing object drops."),
        ("allObjectsDrop", "All objects drop", True, "Adds drops to objects that normally drop nothing."),
        ("objectDropChance", "Object drop chance (%)", 100, "Chance of adding a drop to objects."),
        ("objectsKeepGenerateNum", "Keep object counts", True, "Keeps spawn count when turning an object into a creature."),
        ("randStartingOnion", "Randomize starting onion", True, "Changes the starting Pikmin type."),
        ("randAllOnions", "Randomize other onions", True, "Swaps other onion types at their positions."),
        ("startingFlarlics", "Starting Flarlics", 3, "Number of starting Flarlics at camp."),
    ),
    "General": (
        ("randMaxDrops", "Max units per drop", 3, "Maximum units of each dropped item type."),
        ("dropLimitMax", "Max drop types", 2, "Maximum distinct item types per drop."),
        ("randomiseNight", "Randomize night", True, "Uses the night enemy pool during night expeditions."),
        ("rebirthInterval", "Respawn interval (days)", 5, "Days until defeated enemy groups respawn."),
        ("randIntFunction", "Random distribution", "even", "Even is uniform; LowWeighted favors lower numbers."),
    ),
}

STAT_DESCRIPTIONS = {
    "creatureWeightMultiplier": "scales enemy carrying weight",
    "healthMultiplier": "scales enemy HP",
    "creatureSparkliumMultiplier": "scales Sparklium dropped by enemies",
    "treasureWeightMultiplier": "scales treasure carrying weight",
    "sproutMultiplier": "scales Pikmin sprouts produced by carcasses/pellets",
    "shopMultiplier": "scales Russ's gear shop prices (Raw Materials)",
    "shopUnlockMultiplier": "scales progress/Sparklium needed to unlock items in Russ's shop",
    "freezeMultiplier": "scales ice buildup required to freeze enemies",
    "freezeDamageMultiplier": "scales bonus damage taken while frozen",
    "purpleDirectHitMultiplier": "scales Purple Pikmin direct-hit slam damage",
    "poisonDamageMultiplier": "scales White Pikmin poison damage",
}

GROUPS["Stats"] = tuple(
    (
        key + bound,
        f"{label} ({caption})",
        100,
        f"{caption.capitalize()} random percent ({STAT_DESCRIPTIONS.get(key, 'random multiplier')}; 100 = vanilla).",
    )
    for key, label in STAT_RANGES.items()
    for bound, caption in (("Min", "min"), ("Max", "max"))
) + (("creatureWeights", "Creature weights", {}, "Relative frequency per creature. Weight 0 excludes it."),)

DEFAULTS = {key: default for entries in GROUPS.values() for key, _, default, _ in entries}


def option_name(key):
    return "dandori_" + re.sub(r"(?<!^)(?=[A-Z])", "_", key).lower()


def yaml_options(values):
    result = {"dandori_preset": True}
    for key, value in prepare_settings(validate(values), DEFAULTS).items():
        if key == "randIntFunction":
            value = "low_weighted" if value == "lowWeighted" else "even"
        result[option_name(key)] = value
    return result


def validate(values):
    if not isinstance(values, dict):
        raise ValueError("Preset must be a JSON object.")
    result = dict(DEFAULTS)
    for key, value in values.items():
        if key not in DEFAULTS:
            continue
        default = DEFAULTS[key]
        if type(value) is not type(default):
            raise ValueError(f"Invalid value type for {key}.")
        if type(value) is int:
            low = -999 if key == "randMaterialPiles" else 0
            high = (200 if key.endswith(("MultiplierMin", "MultiplierMax")) else
                    100 if key in ("creatureDropChance", "bossDropChance", "asInfiniteChance", "objectDropChance") else 999)
            if not low <= value <= high:
                raise ValueError(f"{key} must be between {low} and {high}.")
        if key == "randIntFunction" and value not in ("even", "lowWeighted"):
            raise ValueError("Unknown random distribution function.")
        result[key] = value
    return result
