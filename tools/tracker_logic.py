"""Item-based accessibility evaluator and Pikmin 4 game-knowledge rules for the Tracker."""

from __future__ import annotations

import re

AREA_ORDER = (
    "Sun-Speckled Terrace",
    "Blossoming Arcadia",
    "Serene Shores",
    "Hero's Hideaway",
    "Giant's Hearth",
    "Primordial Thicket",
)
AREA_PASSES = {
    "Blossoming Arcadia": "Blossoming Arcadia Pass",
    "Serene Shores": "Serene Shores Pass",
    "Hero's Hideaway": "Hero's Hideaway Pass",
    "Giant's Hearth": "Giant's Hearth Pass",
    "Primordial Thicket": "Primordial Thicket Pass",
}
AREA_TIERS = {name: idx + 1 for idx, name in enumerate(AREA_ORDER)}
PROGRESSIVE_PASS = "Progressive Area Access"
LEGACY_PROGRESSIVE_PASS = "Progressive Area Pass"
PROGRESSIVE_OATCHI = "Progressive Oatchi"
CAVE_ACCESS = "Experimental Cave Access"
NIGHT_REQS = ("Russ Rescued", "Dingo Rescued", "Yonny Rescued", "Leafling Rescued", "Glow Pikmin")
CAVE_RE = re.compile(r"\b(Cave\d{3})\b", re.IGNORECASE)
SPARKLIUM_RE = re.compile(r"^Sparklium Milestone - (\d+)$")

# Verified against worlds/pikmin4/treasure_candidates.json and Pikipedia.
CAVE_NAMES = {
    "Cave001": "Last-Frost Cavern",
    "Cave002": "Crackling Cauldron",
    "Cave003": "Dandori Day Care",
    "Cave004": "Aquiferous Summit",
    "Cave005": "Industrial Maze",
    "Cave006": "Drafty Gallery",
    "Cave007": "Secluded Courtyard",
    "Cave008": "Hotshock Canyon",
    "Cave009": "Sightless Passage",
    "Cave010": "Kingdom of Beasts",
    "Cave011": "Seafloor Resort",
    "Cave012": "Subzero Sauna",
    "Cave013": "Below-Grade Discotheque",
    "Cave014": "Engulfed Castle",
    "Cave015": "Test Tubs",
    "Cave016": "Cavern for a King",
    "Cave017": "Toggle Training",
    "Cave018": "The Mud Pit",
    "Cave019": "Subterranean Swarm",
    "Cave020": "Cliff-Hanger's Hold",
    "Cave021": "Doppelgänger's Den",
    "Cave022": "Frozen Inferno",
    "Cave023": "Plunder Palace",
    "Cave024": "Ultimate Testing Range",
    "Cave025": "Dream Home",
    "Cave026": "Cradle of the Beast",
    "Cave027": "Aerial Incinerator",
    "Cave028": "Strategic Freezeway",
    "Cave029": "Rockaway Cellars",
    "Cave030": "Planning Pools",
    "Cave031": "Hefty Haulway",
    "Cave032": "Oasis of Order",
    "Cave033": "Hectic Hollows",
    "Cave034": "Ice-Cross Course",
    "Cave035": "Trial of the Sage Leaf",
}
CAVE_ID_BY_NAME = {name: cid for cid, name in CAVE_NAMES.items()}

# Mirrors worlds/pikmin4/data.py CAVE_PARENT (verified against RomFS DT_CaveSPLevels.uasset).
CAVE_PARENT = {
    **{f"Cave{i:03}": "Sun-Speckled Terrace" for i in (1, 2, 3, 4, 5, 33)},
    **{f"Cave{i:03}": "Blossoming Arcadia" for i in (6, 7, 8, 9, 10, 29)},
    **{f"Cave{i:03}": "Serene Shores" for i in (11, 12, 13, 14, 15, 34)},
    **{f"Cave{i:03}": "Hero's Hideaway" for i in (21, 22, 23, 31)},
    **{f"Cave{i:03}": "Giant's Hearth" for i in (24, 25, 26, 27, 28, 30)},
    **{f"Cave{i:03}": "Primordial Thicket" for i in (16, 17, 18, 19, 20, 32, 35)},
}

# Verified directly from worlds/pikmin4/world_checks.json (candypop-* markers per cave).
CAVE_CANDYPOPS: dict[str, frozenset[str]] = {
    "Cave002": frozenset({"red"}),
    "Cave004": frozenset({"ice", "red"}),
    "Cave006": frozenset({"ice"}),
    "Cave007": frozenset({"yellow"}),
    "Cave010": frozenset({"red", "rock"}),
    "Cave011": frozenset({"blue"}),
    "Cave012": frozenset({"ice", "white"}),
    "Cave013": frozenset({"red", "wing", "yellow"}),
    "Cave014": frozenset({"purple"}),
    "Cave016": frozenset({"blue", "ice", "purple", "red", "white", "yellow"}),
    "Cave017": frozenset({"white"}),
    "Cave018": frozenset({"wing"}),
    "Cave019": frozenset({"purple", "white"}),
    "Cave021": frozenset({"white"}),
    "Cave022": frozenset({"ice", "red"}),
    "Cave023": frozenset({"purple"}),
    "Cave024": frozenset({"white", "wing"}),
    "Cave025": frozenset({"purple", "wing"}),
    "Cave026": frozenset({"purple"}),
    "Cave027": frozenset({"wing"}),
    "Cave031": frozenset({"purple"}),
    "Cave032": frozenset({"purple"}),
    "Cave034": frozenset({"ice"}),
    "Cave035": frozenset({"purple"}),
}

# Verified Pikmin 4 cave entrance requirements (Pikipedia).
# - Cave004/005/033: high ledges requiring Oatchi Jump (unlocked the day after Russ is rescued).
# - Cave014 (Engulfed Castle): submerged undrainable entrance (Blue Pikmin only).
#   Purple Onion is NOT required because Sublevel 5 provides Purple Candypop Buds.
# - Cave022 (Frozen Inferno): burning stovetop entrance (Red Pikmin only + Scorch Guard from Lab).
JUMP_CAVES = frozenset({"Cave004", "Cave005", "Cave033"})
BLUE_ENTRY_CAVES = frozenset({"Cave014"})
RED_SCORCH_CAVES = frozenset({"Cave022"})

# Heavy treasures verified against worlds/pikmin4/real_treasures.json and Pikipedia.
# Golden Vaulting Table (w=1000) cannot use Oatchi per Pikipedia and needs 100 Purple Pikmin.
HEAVY_TREASURE_WEIGHTS = {
    "Golden Vaulting Table": 1000,
    "King of Meats": 300,
    "Crimson Banquet": 100,
    "Wayward Moon": 50,
    "Contemplation Station": 50,
    "Secret Safe": 50,
    "Mysterious Carriage": 30,
    "Unfinished Statue": 30,
    "Chronos Reactor": 30,
    "Bowsprit": 30,
}

# Advisory cave boss / mechanic hints shown on map hover tooltips (EN / ES).
CAVE_NOTES = {
    "Cave004": ("Requires Oatchi Jump (day after Russ)", "Requiere salto de Oatchi (tras rescatar a Russ)"),
    "Cave005": ("Requires Oatchi Jump (day after Russ)", "Requiere salto de Oatchi (tras rescatar a Russ)"),
    "Cave033": ("Requires Oatchi Jump (day after Russ)", "Requiere salto de Oatchi (tras rescatar a Russ)"),
    "Cave010": ("Rock Candypops inside · Bosses: Empress & Emperor Bulblax", "Candypop Roca dentro · Jefes: Bulbos emperador/reina"),
    "Cave013": ("Boss: Groovy Long Legs", "Jefe: Groovy Long Legs"),
    "Cave014": ("Blue Pikmin entry · Purple Candypops on F5 (Waterwraith)", "Entrada solo con Azules · Candypop Morado en P5 (Waterwraith)"),
    "Cave016": ("Final cave (20F) · Boss: Ancient Sirehound", "Cueva final (20P) · Jefe: Ancient Sirehound"),
    "Cave022": ("Red Pikmin + Scorch Guard entry · Boss: Snowfake Fluttertail", "Entrada con Rojos + Ignífugo · Jefe: Snowfake Fluttertail"),
    "Cave024": ("Boss: Man-at-Legs", "Jefe: Man-at-Legs"),
    "Cave026": ("Boss: Empress Bulblax", "Jefe: Empress Bulblax"),
    "Cave035": ("White (5F) & Purple (10F) Onions", "Cebollas Blanca (P5) y Morada (P10)"),
}


def inventory_counts(inventory: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in inventory or ():
        name = str(item.get("name", "")).strip()
        if not name:
            continue
        try:
            qty = int(item.get("count", 0))
        except (TypeError, ValueError):
            qty = 0
        if qty > 0:
            counts[name] = counts.get(name, 0) + qty
    return counts


def _progressive_area_count(counts: dict[str, int]) -> int:
    return counts.get(PROGRESSIVE_PASS, 0) + counts.get(LEGACY_PROGRESSIVE_PASS, 0)


def _uses_progressive_areas(goal: dict | None, counts: dict[str, int]) -> bool:
    if isinstance(goal, dict) and goal.get("type") == "progressive_areas":
        return True
    if _progressive_area_count(counts) > 0:
        return True
    return False


def has_oatchi_adult(counts: dict[str, int]) -> bool:
    return counts.get(PROGRESSIVE_OATCHI, 0) >= 1


def has_oatchi_rush(counts: dict[str, int]) -> bool:
    return counts.get("Oatchi Rush", 0) >= 1 or counts.get(PROGRESSIVE_OATCHI, 0) >= 2


def has_oatchi_ride(counts: dict[str, int]) -> bool:
    return counts.get("Oatchi Ride", 0) >= 1 or counts.get(PROGRESSIVE_OATCHI, 0) >= 3


def oatchi_tier(counts: dict[str, int]) -> int:
    prog = counts.get(PROGRESSIVE_OATCHI, 0)
    if prog >= 3 or counts.get("Oatchi Ride", 0) >= 1:
        return 3
    if prog == 2 or counts.get("Oatchi Rush", 0) >= 1:
        return 2
    if prog == 1:
        return 1
    return 0


def _check_area_slot(slot: int, counts: dict[str, int], progressive: bool, missing: list[str]) -> None:
    if slot <= 0:
        return
    if progressive:
        have = _progressive_area_count(counts)
        if have < slot:
            need = slot - have
            missing.append(
                f"{PROGRESSIVE_PASS} ×{slot}" if need > 1 else f"{PROGRESSIVE_PASS} (total {slot})"
            )
    elif slot < len(AREA_ORDER):
        pass_name = AREA_PASSES[AREA_ORDER[slot]]
        if counts.get(pass_name, 0) < 1:
            missing.append(pass_name)


def _extract_cave_id(name: str, coord_map: str) -> str | None:
    m = CAVE_RE.search(name) or CAVE_RE.search(coord_map)
    if m:
        return m.group(1).title()
    head = name.split(" - ", 1)[0].strip()
    return CAVE_ID_BY_NAME.get(head)


def evaluate_location(
    name: str,
    category: str,
    checked: bool,
    counts: dict[str, int],
    *,
    goal: dict | None = None,
    story_components: dict | None = None,
    coord_map: str = "",
    coord_pos: tuple[float, float] | None = None,
    active_areas: list[str] | tuple[str, ...] | None = None,
    dandori_preset: dict | None = None,
) -> tuple[str, list[str]]:
    """Return (state, missing_items) where state is 'done', 'accessible', or 'blocked'."""
    if checked:
        return "done", []

    missing: list[str] = []
    comps = story_components if isinstance(story_components, dict) else {}
    progressive = _uses_progressive_areas(goal, counts)
    head = name.split(" - ", 1)[0].strip()

    # 0. Sparklium Milestones (mirrors worlds/pikmin4/__init__.py)
    sp_match = SPARKLIUM_RE.match(name.strip())
    if sp_match:
        amount = int(sp_match.group(1))
        needed_slot = (0 if amount <= 500 else 1 if amount <= 1500 else 2 if amount <= 4000
                       else 3 if amount <= 7000 else 4 if amount <= 11000 else 5)
        max_slot = (len(active_areas) - 1) if active_areas else (len(AREA_ORDER) - 1)
        needed_slot = min(needed_slot, max(0, max_slot))
        _check_area_slot(needed_slot, counts, progressive, missing)
        return ("blocked", missing) if missing else ("accessible", [])

    # Resolve cave ID and effective parent surface area
    cave_id = _extract_cave_id(name, coord_map)
    is_cave = cave_id is not None
    eff_area = head if head in AREA_TIERS else (CAVE_PARENT.get(cave_id, "") if cave_id else "")

    # 1. Area pass check (now also catches cave locations named 'Engulfed Castle - ...')
    if eff_area in AREA_PASSES:
        _check_area_slot(AREA_ORDER.index(eff_area), counts, progressive, missing)

    # 2. Cave key & verified Pikmin 4 cave entrance requirements
    if is_cave and cave_id:
        cave_name = CAVE_NAMES.get(cave_id, cave_id)
        specific_key = f"{cave_name} Key"
        legacy_key = f"{cave_id} Key"
        has_key = (
            counts.get(specific_key, 0) > 0
            or counts.get(legacy_key, 0) > 0
            or counts.get(CAVE_ACCESS, 0) > 0
        )
        if not has_key:
            missing.append(CAVE_ACCESS)
        if comps.get("rescue_logic") and cave_id in JUMP_CAVES and counts.get("Russ Rescued", 0) < 1:
            missing.append("Russ Rescued")
        if comps.get("onion_logic") and cave_id in BLUE_ENTRY_CAVES and counts.get("Blue Onion", 0) < 1:
            missing.append("Blue Onion")
        if cave_id in RED_SCORCH_CAVES:
            if comps.get("onion_logic") and comps.get("randomize_red_onion") and counts.get("Red Onion", 0) < 1:
                missing.append("Red Onion")
            if comps.get("rescue_logic") and counts.get("Russ Rescued", 0) < 1:
                missing.append("Russ Rescued")
        if cave_id == "Cave032" and comps.get("onion_logic"):
            # Oasis of Order (CaveSP012) sits behind the 3 GHibaPoison spouts in Area006.
            has_white = counts.get("White Onion", 0) > 0 or any(
                counts.get(f"{CAVE_NAMES.get(c, c)} Key", 0) > 0
                or counts.get(f"{c} Key", 0) > 0
                or counts.get(CAVE_ACCESS, 0) > 0
                for c in ("Cave012", "Cave019", "Cave021")
            )
            if not has_white:
                missing.append("White Onion or Subzero Sauna/Subterranean Swarm/Doppelgänger's Den Key")

    # 2b. SST_STORY cave-interior markers (0x504BA103..0x504BA10A live inside SST caves/Dandori).
    sst_cave_reqs = {
        "[504BA103]": "Cave001",
        "[504BA104]": "Cave001",
        "[504BA105]": "Cave002",
        "[504BA106]": "Cave004",
        "[504BA107]": "Cave005",
        "[504BA108]": "Cave033",
    }
    for tok, scid in sst_cave_reqs.items():
        if tok in name:
            cname = CAVE_NAMES.get(scid, scid)
            if not (counts.get(f"{cname} Key", 0) > 0
                    or counts.get(f"{scid} Key", 0) > 0
                    or counts.get(CAVE_ACCESS, 0) > 0):
                missing.append(f"{cname} Key")
            if comps.get("rescue_logic") and scid in JUMP_CAVES and counts.get("Russ Rescued", 0) < 1:
                missing.append("Russ Rescued")
            if scid == "Cave033" and comps.get("oatchi_logic") and not has_oatchi_rush(counts):
                missing.append(PROGRESSIVE_OATCHI + " ×2")
            break
    if "[504BA109]" in name:
        if not (counts.get("Dandori Challenges Key", 0) > 0
                or counts.get("Dandori Challenge Key (SP001)", 0) > 0
                or counts.get(CAVE_ACCESS, 0) > 0):
            missing.append("Dandori Challenges Key")
    elif "[504BA10A]" in name:
        if not (counts.get("Dandori Battles Key", 0) > 0
                or counts.get("Dandori Battle Key (VS000)", 0) > 0
                or counts.get(CAVE_ACCESS, 0) > 0):
            missing.append("Dandori Battles Key")

    # 3. Night expeditions
    is_night = name.startswith("Night Expedition -") or "/night" in coord_map.lower()
    if is_night:
        for req in NIGHT_REQS:
            if counts.get(req, 0) < 1:
                missing.append(req)

    # 4. Story-gated, surface subregion barriers (all 6 areas) & heavy treasures (RomFS + Pikipedia)
    def _any_of_available(onions: tuple[str, ...] = (), caves: tuple[str, ...] = ()) -> bool:
        if onions and not comps.get("onion_logic"):
            return True
        if comps.get("onion_logic") and any(counts.get(on, 0) > 0 for on in onions):
            return True
        if caves:
            active_set = set(active_areas) if active_areas else None
            for cid in caves:
                if active_set is not None and CAVE_PARENT.get(cid) not in active_set:
                    continue
                cname = CAVE_NAMES.get(cid, cid)
                if (
                    counts.get(f"{cname} Key", 0) > 0
                    or counts.get(f"{cid} Key", 0) > 0
                    or counts.get(CAVE_ACCESS, 0) > 0
                ):
                    return True
        return (not comps.get("onion_logic")) and not caves

    def _has_cave_or_onion(cave_code: str, *onion_names: str) -> bool:
        return _any_of_available(onion_names, (cave_code,))

    if eff_area == "Sun-Speckled Terrace" and not is_cave:
        if "[504BA101]" in name:
            if not _has_cave_or_onion("Cave001", "Ice Onion"):
                missing.append("Ice Onion or Last-Frost Cavern Key")
        elif "Orb of Destruction" in name:
            if not _has_cave_or_onion("Cave001", "Ice Onion", "Blue Onion"):
                missing.append("Ice/Blue Onion or Last-Frost Cavern Key")
        if "[504BA100]" in name:
            if not _has_cave_or_onion("Cave002"):
                missing.append("Crackling Cauldron Key")
        elif any(t in name for t in ("Satellite Shield", "Snack Bean", "Mysterious Carriage")):
            if not _has_cave_or_onion("Cave002", "Yellow Onion"):
                missing.append("Yellow Onion or Crackling Cauldron Key")
        if "Fire-Breathing Feast" in name or "Talisman of Life (Moon)" in name:
            if not _has_cave_or_onion("Cave004"):
                missing.append("Aquiferous Summit Key")
            if comps.get("rescue_logic") and counts.get("Russ Rescued", 0) < 1:
                missing.append("Russ Rescued")
        if comps.get("onion_logic") and comps.get("randomize_red_onion"):
            if "Double Dragon-Eyed Scope" in name and counts.get("Red Onion", 0) < 1:
                missing.append("Red Onion")
            elif "Child of the Earth" in name:
                can_carry_7 = counts.get("Red Onion", 0) >= 1 or (
                    comps.get("oatchi_logic") and has_oatchi_adult(counts)
                )
                if not can_carry_7:
                    missing.append("Red Onion")
        if comps.get("oatchi_logic") and "Temporal Mechanism" in name:
            if not has_oatchi_rush(counts):
                missing.append(PROGRESSIVE_OATCHI + " ×2")
        # Coordinate-based AREA001 subregions (verified against AP_Area001_P_Objects.uasset)
        if coord_pos is not None:
            cx, cy = coord_pos
            if cx <= -3200.0 and cy <= -1000.0:
                if not _has_cave_or_onion("Cave004"):
                    missing.append("Aquiferous Summit Key")
                if comps.get("rescue_logic") and counts.get("Russ Rescued", 0) < 1:
                    missing.append("Russ Rescued")
            elif cx <= -2100.0:
                if not _has_cave_or_onion("Cave002", "Yellow Onion"):
                    missing.append("Yellow Onion or Crackling Cauldron Key")
            elif -1195.0 <= cx <= 605.0 and 1980.0 <= cy <= 3180.0 and "water water" not in name.lower():
                if not _has_cave_or_onion("Cave001", "Ice Onion", "Blue Onion"):
                    missing.append("Ice/Blue Onion or Last-Frost Cavern Key")
            elif 400.0 <= cx <= 1150.0 and -1550.0 <= cy <= -950.0 and comps.get("oatchi_logic"):
                if not has_oatchi_rush(counts):
                    missing.append(PROGRESSIVE_OATCHI + " ×2")
    elif eff_area == "Blossoming Arcadia" and not is_cave:
        if "[504B9004]" in name:
            # Anti-cycle: Yellow Onion spot never requires Yellow Onion itself.
            if not _any_of_available((), ("Cave007", "Cave002")):
                missing.append("Secluded Courtyard Key or Crackling Cauldron Key")
        elif any(t in name for t in ("Floral Instigator", "Wind Detector", "Octoplus", "Mooching Vase")):
            if not _any_of_available(("Yellow Onion",), ("Cave007", "Cave002")):
                missing.append("Yellow Onion or Secluded Courtyard/Crackling Cauldron Key")
        elif any(t in name for t in ("Velvety Dreamdrop", "Wayward Moon", "Sphere of Fuzzy Feelings")):
            if not _any_of_available(("Ice Onion",), ("Cave006", "Cave001")):
                missing.append("Ice Onion or Drafty Gallery/Last-Frost Cavern Key")
        if coord_pos is not None:
            cx, cy = coord_pos
            if "[504B9004]" not in name and ((cx >= 1200.0 and cy <= -1300.0) or (cx <= -2200.0 and cy >= 800.0)):
                if not _any_of_available(("Yellow Onion",), ("Cave007", "Cave002")):
                    missing.append("Yellow Onion or Secluded Courtyard/Crackling Cauldron Key")
            elif -900.0 <= cx <= 2100.0 and cy >= 1700.0:
                if not _any_of_available(("Ice Onion",), ("Cave006", "Cave001")):
                    missing.append("Ice Onion or Drafty Gallery/Last-Frost Cavern Key")
            elif "Defeat encounter" in name and -1450.0 <= cx <= -900.0 and -760.0 <= cy <= 380.0:
                if not _any_of_available(("Blue Onion", "Ice Onion"), ("Cave001", "Cave006")):
                    missing.append("Blue/Ice Onion or Last-Frost/Drafty Key")
    elif eff_area == "Serene Shores" and not is_cave:
        if "[504B9008]" in name:
            # Anti-cycle: Blue Onion spot never requires Blue Onion itself.
            if not _any_of_available(("Ice Onion",), ("Cave001", "Cave006")):
                missing.append("Ice Onion or Last-Frost Cavern/Drafty Gallery Key")
        elif "switchable drain" in name.lower() and (
            "[50500303]" in name
            or (coord_pos is not None and coord_pos[0] <= -3000.0 and coord_pos[1] <= -3000.0)
        ):
            if not _any_of_available(("Blue Onion", "Ice Onion"), ("Cave001", "Cave006")):
                missing.append("Blue/Ice Onion")
    elif eff_area == "Hero's Hideaway" and not is_cave:
        if "[504B9018]" in name:
            # Anti-cycle: Ice Onion trapped in Hydro Jelly never requires Ice Onion itself.
            if not _any_of_available((), ("Cave001", "Cave004", "Cave006", "Cave022")):
                missing.append("Ice Candypop Cave Key (Last-Frost/Aquiferous/Drafty/Frozen)")
    elif eff_area == "Giant's Hearth" and not is_cave:
        if "Birdy Bed" in name:
            if not _any_of_available(("Blue Onion", "Ice Onion"), ("Cave001", "Cave006")):
                missing.append("Blue/Ice Onion")
    elif eff_area == "Primordial Thicket" and not is_cave:
        if "[504B9014]" in name or "[504B9011]" in name or "Mock Bottom" in name:
            # Poison spouts / mushrooms guard Wing Onion (anti-cycle: never requires Wing Onion).
            if not _any_of_available(("White Onion",), ("Cave012", "Cave019", "Cave021")):
                missing.append("White Onion or Subzero Sauna/Subterranean Swarm/Doppelgänger's Den Key")
        elif any(t in name for t in ("Beckoning Mannequin", "Bathing Pool")):
            if not _any_of_available(("Wing Onion", "Ice Onion"), ("Cave001", "Cave006")):
                missing.append("Wing Onion / Ice Onion")
        if coord_pos is not None:
            cx, cy = coord_pos
            if cx <= -2800.0 and 900.0 <= cy <= 1800.0:
                if not _any_of_available(("White Onion",), ("Cave012", "Cave019", "Cave021")):
                    missing.append("White Onion or Subzero Sauna/Subterranean Swarm/Doppelgänger's Den Key")
    if comps.get("onion_logic") and "Unfloatable Boat" in name and not is_cave:
        if counts.get("Blue Onion", 0) < 1:
            missing.append("Blue Onion")
    if category in ("Tesoros", "Treasures"):
        for tname, weight in HEAVY_TREASURE_WEIGHTS.items():
            if tname not in name:
                continue
            if weight >= 1000:
                if comps.get("onion_logic") and counts.get("Purple Onion", 0) < 1:
                    missing.append("Purple Onion")
                if comps.get("flarlic_logic") and counts.get("Flarlic", 0) < 8:
                    missing.append("Flarlic ×8")
            elif comps.get("flarlic_logic"):
                cap = field_cap_from_counts(counts)
                can_carry = (
                    cap >= weight
                    or counts.get("Purple Onion", 0) >= 1
                    or has_oatchi_adult(counts)
                )
                if not can_carry:
                    need_fl = min(8, (weight - 20 + 9) // 10)
                    missing.append(f"Flarlic ×{need_fl}")
            break

    # 5. Creaturesanity / encounter combat logic (mirrors worlds/pikmin4/__init__.py)
    if category in ("Criaturas", "Creatures") and "Defeat encounter" in name:
        tier = AREA_TIERS.get(eff_area, 2)
        rand_creatures = isinstance(dandori_preset, dict) and bool(dandori_preset.get("randCreatures"))
        boss_pool = rand_creatures and (
            bool(dandori_preset.get("allBosses"))
            or not bool(dandori_preset.get("retainNonBosses", True))
        )
        if comps.get("oatchi_logic"):
            req_oa = 0
            if boss_pool or tier >= 3 or (tier >= 2 and is_cave):
                req_oa = 2
            elif rand_creatures:
                req_oa = 2 if (is_cave or is_night or tier >= 2) else 1
            if req_oa == 2 and not has_oatchi_rush(counts):
                missing.append(PROGRESSIVE_OATCHI + " ×2")
            elif req_oa == 1 and not has_oatchi_adult(counts):
                missing.append(PROGRESSIVE_OATCHI + " ×1")
        if comps.get("flarlic_logic"):
            req_fl = 0
            if boss_pool:
                req_fl = min(6, max(3, tier))
            elif rand_creatures:
                req_fl = 1 if (tier == 1 and not is_cave and not is_night) else min(6, max(2, tier - 1 + (1 if (is_cave or is_night) else 0)))
            elif tier >= 2 or is_cave or is_night:
                req_fl = min(6, max(1, tier - 1) + (1 if (is_cave or is_night) else 0))
            if req_fl and counts.get("Flarlic", 0) < req_fl:
                missing.append(f"Flarlic ×{req_fl}")
        if comps.get("onion_logic"):
            req_onions: list[str] = []
            if comps.get("randomize_red_onion"):
                req_onions.append("Red Onion")
            if boss_pool:
                req_onions.extend(("Yellow Onion", "Blue Onion", "Ice Onion", "Rock Onion"))
            elif rand_creatures:
                req_onions.extend(("Yellow Onion", "Ice Onion", "Rock Onion"))
                if tier >= 2 or is_cave:
                    req_onions.append("Blue Onion")
            else:
                if tier >= 3:
                    req_onions.extend(("Yellow Onion", "Blue Onion"))
                if tier >= 5:
                    req_onions.extend(("Ice Onion", "Rock Onion"))
            for onion in dict.fromkeys(req_onions):
                if counts.get(onion, 0) < 1:
                    missing.append(onion)

    # 6. Gates, breakables & elemental hazards (Candypop-aware inside caves)
    gates_preserved = (
        not isinstance(dandori_preset, dict)
        or not dandori_preset.get("randObjects")
        or bool(dandori_preset.get("excludeGates"))
    )
    if comps.get("oatchi_logic") and "breakable pot" in name.lower():
        if not has_oatchi_rush(counts):
            missing.append(PROGRESSIVE_OATCHI + " ×2")
    if comps.get("onion_logic") and gates_preserved:
        candypops = CAVE_CANDYPOPS.get(cave_id, frozenset()) if cave_id else frozenset()
        low = name.lower()
        if "gate electric" in low:
            if "yellow" not in candypops and counts.get("Yellow Onion", 0) < 1:
                missing.append("Yellow Onion")
        elif "gate ice" in low:
            if "ice" not in candypops and counts.get("Ice Onion", 0) < 1:
                missing.append("Ice Onion")
        elif "gate crystal" in low or "breakable crystal" in low:
            if "rock" not in candypops and counts.get("Rock Onion", 0) < 1:
                missing.append("Rock Onion")
        elif "breakable hydrojelly" in low:
            if "ice" not in candypops and counts.get("Ice Onion", 0) < 1:
                missing.append("Ice Onion")
        elif any(tok in low for tok in ("hazardspout poison", "breakable spotcappoison", "breakable kingcappoison")):
            if "white" not in candypops and counts.get("White Onion", 0) < 1:
                missing.append("White Onion")
        elif "water swamp" in low:
            has_swamp_clear = (
                "ice" in candypops
                or "wing" in candypops
                or counts.get("Ice Onion", 0) >= 1
                or counts.get("Wing Onion", 0) >= 1
            )
            if not has_swamp_clear:
                missing.append("Ice Onion / Wing Onion")

    dedup = list(dict.fromkeys(missing))
    return ("blocked", dedup) if dedup else ("accessible", [])


def describe_location_notes(name: str, coord_map: str = "", lang: str = "en") -> str:
    """Return optional concise game-knowledge hint (cave name/boss or heavy weight) for map tooltips."""
    idx = 1 if lang == "es" else 0
    parts: list[str] = []
    cave_id = _extract_cave_id(name, coord_map)
    if cave_id:
        cname = CAVE_NAMES.get(cave_id)
        if cname and cname not in name:
            parts.append(cname)
        note = CAVE_NOTES.get(cave_id)
        if note:
            parts.append(note[idx])
    for tname, weight in HEAVY_TREASURE_WEIGHTS.items():
        if tname in name:
            if weight >= 1000:
                parts.append(
                    "Peso 1000 (100 Morados, sin Oatchi)" if lang == "es" else "Weight 1000 (100 Purples, no Oatchi)"
                )
            else:
                parts.append(f"Peso {weight}" if lang == "es" else f"Weight {weight}")
            break
    return " · ".join(parts)


def parse_current_level(raw: str) -> str | None:
    """Parse current-level.native content ('P4LV1\\n<LEVEL>\\n')."""
    lines = [line.strip() for line in (raw or "").splitlines() if line.strip()]
    if len(lines) >= 2 and lines[0] == "P4LV1":
        return lines[1].upper()
    return None


def parse_player_pos(raw: str) -> tuple[str, float, float, float] | None:
    """Parse player-pos.native ('P4POS1\\n<LEVEL>\\n<X> <Y> <Z>\\n')."""
    lines = [line.strip() for line in (raw or "").splitlines() if line.strip()]
    if len(lines) < 3 or lines[0] != "P4POS1":
        return None
    parts = lines[2].split()
    if len(parts) < 2:
        return None
    try:
        x = float(parts[0])
        y = float(parts[1])
        z = float(parts[2]) if len(parts) >= 3 else 0.0
    except ValueError:
        return None
    return (lines[1].upper(), x, y, z)


# Verified against worlds/pikmin4 catalogs & tools/import_dandori_catalog.py.
AREA_NAMES_ES = {
    "AREA001": "Patio soleado",
    "AREA002": "Jardín de recreo",
    "AREA003": "Orillas serenas",
    "AREA004": "Hogar del gigante",
    "AREA006": "Matorral primordial",
    "AREA010": "Refugio del héroe",
}

# Compact OoT/PopTracker-style key item badges: (item_name, short_label, active_color)
KEY_ITEM_BADGES = (
    ("Red Onion", "Rojo", "#ff6b6b"),
    ("Yellow Onion", "Amar.", "#ffd43b"),
    ("Blue Onion", "Azul", "#4dabf7"),
    ("Ice Onion", "Hielo", "#74c0fc"),
    ("Rock Onion", "Roca", "#adb5bd"),
    ("Wing Onion", "Alado", "#f783ac"),
    ("White Onion", "Blanco", "#f8f9fa"),
    ("Purple Onion", "Morado", "#b197fc"),
    ("Glow Pikmin", "Glow", "#a9e34b"),
    ("Progressive Oatchi", "Oatchi", "#ffa94d"),
    ("Russ Rescued", "Russ", "#63e6be"),
    ("Dingo Rescued", "Dingo", "#63e6be"),
    ("Yonny Rescued", "Yonny", "#63e6be"),
    ("Leafling Rescued", "Leaf.", "#63e6be"),
)


def badge_label(item_name: str, fallback: str, lang: str = "en") -> str:
    """Return localized compact badge text for an inventory item."""
    from tools.i18n import BADGE_LABELS
    return BADGE_LABELS.get(lang, BADGE_LABELS["en"]).get(item_name, fallback)


def field_cap_from_counts(counts: dict[str, int]) -> int:
    """Compute current Pikmin field cap from received Flarlic items (20 -> 100)."""
    return min(100, 20 + 10 * max(0, int(counts.get("Flarlic", 0))))


def format_map_label(raw_map: str, lang: str = "es") -> str:
    """Format an internal map key like 'Area001/day' or 'Cave003/Cave003_F01' into a friendly label."""
    text = (raw_map or "").strip()
    if not text:
        return "Unknown" if lang == "en" else "Desconocido"
    from tools.i18n import AREA_NAMES, tr
    head = text.split("/", 1)[0].upper()
    names = AREA_NAMES.get(lang, AREA_NAMES["en"])
    if head in names:
        return f"{names[head]} ({text})"
    cave = re.match(r"^Cave(\d{3})/Cave\d{3}_F(\d{2})$", text, re.IGNORECASE)
    if cave:
        prefix = tr("cave_floor", lang, num=int(cave.group(1)), floor=int(cave.group(2)) + 1)
        return f"{prefix} ({text})"
    return text


def tracker_stats(rows: list[tuple]) -> dict[str, int]:
    """Summarize (id, name, checked, category, state, missing) tuples."""
    acc = sum(1 for r in rows if r[4] == "accessible")
    blk = sum(1 for r in rows if r[4] == "blocked")
    dn = sum(1 for r in rows if r[4] == "done")
    return {"accessible": acc, "blocked": blk, "done": dn, "total": len(rows)}


def match_map_for_level(level: str, choices: list[str]) -> str | None:
    """Match an Unreal level code (e.g. AREA001, CAVE003_F01) to the best Tracker map choice."""
    target = (level or "").strip().upper()
    if not target or not choices:
        return None
    for choice in choices:
        cu = choice.upper()
        if cu == target or cu.endswith("/" + target) or cu.endswith("/" + target + ")") or f"({target})" in cu:
            return choice
    for choice in choices:
        cu = choice.upper()
        if cu.startswith(target + "/") or f"({target}/" in cu:
            return choice
    for choice in choices:
        if target in choice.upper():
            return choice
    return None
