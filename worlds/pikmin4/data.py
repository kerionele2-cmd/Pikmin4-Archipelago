"""Dandori-derived overworld treasure markers and prototype progression."""

from dataclasses import dataclass
import json
from pkgutil import get_data


@dataclass(frozen=True)
class Area:
    name: str
    pass_name: str | None


AREAS = (
    Area("Sun-Speckled Terrace", None),
    Area("Blossoming Arcadia", "Blossoming Arcadia Pass"),
    Area("Serene Shores", "Serene Shores Pass"),
    Area("Hero's Hideaway", "Hero's Hideaway Pass"),
    Area("Giant's Hearth", "Giant's Hearth Pass"),
    Area("Primordial Thicket", "Primordial Thicket Pass"),
)

ITEM_BASE = 0x504B4000
LOCATION_BASE = 0x504B4100
PASS_NAMES = tuple(area.pass_name for area in AREAS if area.pass_name is not None)
ITEM_IDS = {name: ITEM_BASE + index for index, name in enumerate(PASS_NAMES)}
FILLER = "Supply Cache"
ITEM_IDS[FILLER] = ITEM_BASE + 5

FILLER_ITEMS = (
    "Raw Material x10",
    "Raw Material x20",
    "Raw Material x30",
    "Bomb Rock",
    "Ice Blast",
    "Mine",
    "Trackonator",
    "Lightning Shock",
    "Pikpik Carrot",
    "Scrummy Bone",
    "Emergency Kit",
    "Ultra-Spicy Spray",
    "Glow Seed",
)
FILLER_ITEM_WEIGHTS = (18, 12, 6, 10, 10, 6, 5, 4, 8, 8, 5, 7, 7)
for _filler_idx, _filler_name in enumerate(FILLER_ITEMS):
    ITEM_IDS[_filler_name] = ITEM_BASE + 0x400 + _filler_idx
FILLER_ITEM_NAMES = frozenset(FILLER_ITEMS) | {FILLER}

_catalog = json.loads(get_data(__package__, "treasures.json").decode("utf-8"))
TREASURES = tuple(_catalog["treasures"])
CANDIDATES = tuple(json.loads(get_data(__package__, "treasure_candidates.json").decode("utf-8"))["treasures"])
EXPLORATION = tuple(json.loads(get_data(__package__, "exploration_catalog.json").decode("utf-8"))["markers"])
WORLD_CHECKS = tuple(json.loads(get_data(__package__, "world_checks.json").decode("utf-8"))["markers"])
WORLD_CHECKS_BY_ID = {marker["id"]: marker for marker in WORLD_CHECKS}

CAVE_ACCESS = "Experimental Cave Access"
ITEM_IDS[CAVE_ACCESS] = ITEM_BASE + 6
TREASURE_TOKEN = "Treasure Token"
ITEM_IDS[TREASURE_TOKEN] = ITEM_BASE + 7
PROGRESSIVE_AREA = "Progressive Area Access"
ITEM_IDS[PROGRESSIVE_AREA] = ITEM_BASE + 8
OLIMAR_RESCUED = "Olimar Rescued"
ITEM_IDS[OLIMAR_RESCUED] = ITEM_BASE + 9

# Cave identifiers are stable across the pinned Dandori catalog.
CAVES = {t["group"]: t["area"] for t in CANDIDATES if t["kind"] == "cave"}
# Verified against RomFS GameScene/DT_CaveSPLevels.uasset (sequential gray-lid Dandori Challenges)
# and Pikipedia. Every cave in CAVES must have a parent area so none leak into Sphere 1 Menu.
CAVE_PARENT = {
    **{f"Cave{i:03}": "Sun-Speckled Terrace" for i in (1, 2, 3, 4, 5, 33)},
    **{f"Cave{i:03}": "Blossoming Arcadia" for i in (6, 7, 8, 9, 10, 29)},
    **{f"Cave{i:03}": "Serene Shores" for i in (11, 12, 13, 14, 15, 34)},
    **{f"Cave{i:03}": "Hero's Hideaway" for i in (21, 22, 23, 31)},
    **{f"Cave{i:03}": "Giant's Hearth" for i in (24, 25, 26, 27, 28, 30)},
    **{f"Cave{i:03}": "Primordial Thicket" for i in (16, 17, 18, 19, 20, 32, 35)},
}

# Verified against RomFS GameScene/DT_CaveSPLevels.uasset (sequential story-mode order).
DANDORI_SP_BY_CAVE = {
    "Cave003": "CaveSP001",
    "Cave008": "CaveSP002",
    "Cave029": "CaveSP003",
    "Cave015": "CaveSP004",
    "Cave034": "CaveSP005",
    "Cave031": "CaveSP006",
    "Cave027": "CaveSP007",
    "Cave028": "CaveSP008",
    "Cave030": "CaveSP009",
    "Cave017": "CaveSP010",
    "Cave020": "CaveSP011",
    "Cave032": "CaveSP012",
}


def cave_key(group: str) -> str:
    return f"{CAVES[group]} Key"


for group in sorted(CAVES):
    ITEM_IDS[cave_key(group)] = ITEM_BASE + 0x100 + int(group[4:])

DANDORI_CHALLENGES_KEY = "Dandori Challenges Key"
DANDORI_BATTLES_KEY = "Dandori Battles Key"
ITEM_IDS[DANDORI_CHALLENGES_KEY] = ITEM_BASE + 0x540
ITEM_IDS[DANDORI_BATTLES_KEY] = ITEM_BASE + 0x541

# Real RomFS parent areas for gray-lid Dandori Challenges (GMadoriPoko_C / CaveSP*)
# and orange-lid Dandori Battles (GMadoriArena_C / CaveVS*).
DANDORI_SP_CAVES = {
    "CaveSP001": "Sun-Speckled Terrace",
    "CaveSP002": "Blossoming Arcadia",
    "CaveSP003": "Blossoming Arcadia",
    "CaveSP004": "Serene Shores",
    "CaveSP005": "Serene Shores",
    "CaveSP006": "Hero's Hideaway",
    "CaveSP007": "Giant's Hearth",
    "CaveSP008": "Giant's Hearth",
    "CaveSP009": "Giant's Hearth",
    "CaveSP010": "Primordial Thicket",
    "CaveSP011": "Primordial Thicket",
    "CaveSP012": "Primordial Thicket",
}
DANDORI_VS_CAVES = {
    "CaveVS000": "Sun-Speckled Terrace",
    "CaveVS001": "Blossoming Arcadia",
    "CaveVS002": "Serene Shores",
    "CaveVS003": "Hero's Hideaway",
    "CaveVS004": "Giant's Hearth",
    "CaveVS005": "Primordial Thicket",
}


def dandori_cave_key(group: str) -> str:
    if group.startswith("CaveSP"):
        return f"Dandori Challenge Key ({group[4:]})"
    if group.startswith("CaveVS"):
        return f"Dandori Battle Key ({group[4:]})"
    raise ValueError(f"Unknown Dandori cave group: {group}")


for _group in sorted(DANDORI_SP_CAVES):
    ITEM_IDS[dandori_cave_key(_group)] = ITEM_BASE + 0x500 + int(_group[6:])
for _group in sorted(DANDORI_VS_CAVES):
    ITEM_IDS[dandori_cave_key(_group)] = ITEM_BASE + 0x520 + int(_group[6:])

STORY_MARKERS = tuple(json.loads(get_data(__package__, "story_catalog.json").decode("utf-8"))["markers"])
ONION_TYPES = ("Yellow", "Blue", "Ice", "Rock", "Wing", "White", "Purple")
STORY_ITEMS = tuple(f"{color} Onion" for color in ONION_TYPES) + (
    "Flarlic", "Russ Rescued", "Dingo Rescued", "Yonny Rescued", "Leafling Rescued", "Oatchi Rush", "Glow Pikmin",
    "Red Onion", "Oatchi Ride", "Progressive Oatchi")
for index, name in enumerate(STORY_ITEMS):
    ITEM_IDS[name] = ITEM_BASE + 0x200 + index

# The pinned map data has no daytime treasure markers for Sun-Speckled Terrace.
# Pikipedia lists these surface treasures; positions remain unverified.
SST_TREASURES = ("Aspiration-Ritual Ball", "Child of the Earth", "Double Dragon-Eyed Scope",
                 "Fire-Breathing Feast", "Lesser Mock Bottom", "Mysterious Carriage",
                 "Orb of Destruction", "Perforated Raft", "Perforated Raft", "Satellite Shield",
                 "Snack Bean", "Sunseed Berry", "Talisman of Life (Moon)", "Temporal Mechanism")
STORY_EXTRA = tuple({"id": 0x504BA000 + i, "area": "Sun-Speckled Terrace",
                     "name": name, "marker": i, "kind": "supplemental", "map": "Pikipedia"}
                    for i, name in enumerate(SST_TREASURES))

_real_catalog = json.loads(get_data(__package__, "real_treasures.json").decode("utf-8"))
REAL_TREASURES = _real_catalog.get("codes", {})
REAL_CODE_BY_NAME: dict[str, str] = {}
TREASURE_ITEM_BY_CODE: dict[str, str] = {}
_used_item_names: set[str] = set(ITEM_IDS)
for _index, (_code, _info) in enumerate(sorted(REAL_TREASURES.items())):
    _name_en = str(_info.get("name_en", _code)).strip()
    _item_name = f"Treasure: {_name_en}"
    if _item_name in _used_item_names:
        _item_name = f"Treasure: {_name_en} ({_code})"
    _used_item_names.add(_item_name)
    ITEM_IDS[_item_name] = ITEM_BASE + 0x300 + _index
    TREASURE_ITEM_BY_CODE[_code.upper()] = _item_name
    for _k in ("name_en", "name_es"):
        _n = str(_info.get(_k, "")).strip().casefold()
        if _n and _n not in REAL_CODE_BY_NAME:
            REAL_CODE_BY_NAME[_n] = _code.upper()
TREASURE_ITEM_NAMES = frozenset(TREASURE_ITEM_BY_CODE.values())

# Enrich Sun-Speckled Terrace surface treasures with real OTA codes when matched.
# Talisman of Life (Moon) is dropped by GHari_C (Porquillion) in AP_Area001_P_Teki_Day.uasset
# with code OTAHANAFUDAC (absent from real_treasures.json; patching here preserves ITEM_IDS).
STORY_EXTRA = tuple(
    {**t, "treasure_id": "OTAHANAFUDAC", "map": "Area001/day.json"}
    if t["name"] == "Talisman of Life (Moon)"
    else (
        {**t, "treasure_id": REAL_CODE_BY_NAME[t["name"].strip().casefold()], "map": "Area001/day.json"}
        if t["name"].strip().casefold() in REAL_CODE_BY_NAME
        else t
    )
    for t in STORY_EXTRA
)
SST_STORY = tuple({"id": 0x504BA100 + i, "area": "Sun-Speckled Terrace", "group": "Area001",
                   "map": "Area001/day.json", "kind": kind, "index": i}
                  for i, kind in enumerate(("yellow", "blue", "flarlic", "flarlic",
                                            "castaway", "castaway", "castaway", "castaway",
                                            "castaway", "leafling", "leafling")))
NIGHT_CHECKS = ("Ancient Arches", "Rugged Scaffold")


def story_location_name(marker):
    return f'{marker.get("area") or marker["group"]} - {marker["kind"].title()} [{marker["id"]:X}]'


def field_limit(flarlic_count):
    """Normal difficulty, with the field cap increased by each Flarlic."""
    return min(100, 20 + 10 * max(0, flarlic_count))
TITLE_LOCATION = "Title Screen - First Boot"


def treasure_location_name(treasure: dict) -> str:
    marker = str(treasure["marker"] + 1)
    if "kind" in treasure:
        marker = f'{treasure["map"]} #{marker}'
    return f'{treasure["area"]} - {treasure["name"]} [{marker}]'


LOCATION_IDS = {TITLE_LOCATION: LOCATION_BASE}
LOCATION_IDS.update({treasure_location_name(t): t["id"] for t in TREASURES})
LOCATION_IDS.update({treasure_location_name(t): t["id"] for t in CANDIDATES})
for marker in STORY_MARKERS + SST_STORY:
    LOCATION_IDS[story_location_name(marker)] = marker["id"]
def exploration_location_name(marker):
    label = {"entrances": "Entrance discovered", "wild": "Wild Pikmin found",
             "routes": "Route discovered", "materials": "Materials found"}[marker["kind"]]
    return f'{marker["area"] or marker["group"]} - {label} [{marker["id"]:X}]'


def world_check_name(marker):
    action = {"encounters": "Defeat encounter", "breakables": "Resolve object slot",
              "mechanisms": "Resolve mechanism slot", "discoveries": "Discover feature"}[marker["category"]]
    feature = marker["type"].replace("-", " ").title()
    area = marker["area"] or CAVE_PARENT.get(marker["group"]) or (
        "Rescue Command Post" if marker["mode"] == "command_post" else marker["group"])
    return f'{area} - {action} · {feature} [{marker["map"]} #{marker["index"] + 1}]'


for marker in WORLD_CHECKS:
    name = world_check_name(marker)
    if name in LOCATION_IDS:
        raise ValueError(f"Duplicate world check: {name}")
    LOCATION_IDS[name] = marker["id"]


for marker in EXPLORATION:
    LOCATION_IDS[exploration_location_name(marker)] = marker["id"]
for treasure in STORY_EXTRA:
    LOCATION_IDS[treasure_location_name(treasure)] = treasure["id"]
for index, name in enumerate(NIGHT_CHECKS):
    LOCATION_IDS[f"Night Expedition - {name}"] = 0x504BA200 + index
SPARKLIUM_BASE = 0x504BA300
SPARKLIUM_MILESTONES = tuple(range(100, 13001, 100))
SPARKLIUM_AREA_THRESHOLDS = (1500, 4000, 7000, 11000, 13000)


def sparklium_location_name(amount: int) -> str:
    return f"Sparklium Milestone - {int(amount)}"


def sparklium_location_id(amount: int) -> int:
    return SPARKLIUM_BASE + (int(amount) // 100 - 1)


for amount in SPARKLIUM_MILESTONES:
    LOCATION_IDS[sparklium_location_name(amount)] = sparklium_location_id(amount)
GOAL_LOCATION = "Complete Prototype Expedition"
VICTORY = "Prototype Victory"


# Shared categories for the tracker. Location names and IDs remain stable.
CHECK_CATEGORY_NAMES = ("Tesoros", "Criaturas", "Objetos", "Rutas y entorno", "Historia", "General")
LOCATION_CATEGORIES = {LOCATION_BASE: "General"}
for amount in SPARKLIUM_MILESTONES:
    LOCATION_CATEGORIES[sparklium_location_id(amount)] = "General"
for treasure in TREASURES + CANDIDATES + STORY_EXTRA:
    LOCATION_CATEGORIES[treasure["id"]] = "Tesoros"
for marker in STORY_MARKERS + SST_STORY:
    LOCATION_CATEGORIES[marker["id"]] = "Historia"
for index, _ in enumerate(NIGHT_CHECKS):
    LOCATION_CATEGORIES[0x504BA200 + index] = "Historia"
for marker in EXPLORATION:
    LOCATION_CATEGORIES[marker["id"]] = {
        "wild": "Criaturas", "materials": "Objetos", "entrances": "Rutas y entorno",
        "routes": "Rutas y entorno"}[marker["kind"]]
for marker in WORLD_CHECKS:
    LOCATION_CATEGORIES[marker["id"]] = {
        "encounters": "Criaturas", "breakables": "Objetos",
        "mechanisms": "Rutas y entorno", "discoveries": "Rutas y entorno"}[marker["category"]]
