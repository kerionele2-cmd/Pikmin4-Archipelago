"""Lightweight item-based accessibility evaluator for the Pikmin 4 Tracker."""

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
PROGRESSIVE_PASS = "Progressive Area Pass"
CAVE_ACCESS = "Experimental Cave Access"
NIGHT_REQS = ("Russ Rescued", "Dingo Rescued", "Yonny Rescued", "Leafling Rescued", "Glow Pikmin")
CAVE_RE = re.compile(r"\b(Cave\d{3})\b", re.IGNORECASE)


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


def _uses_progressive_areas(goal: dict | None, counts: dict[str, int]) -> bool:
    if isinstance(goal, dict) and goal.get("type") == "progressive_areas":
        return True
    if counts.get(PROGRESSIVE_PASS, 0) > 0:
        return True
    return False


def evaluate_location(
    name: str,
    category: str,
    checked: bool,
    counts: dict[str, int],
    *,
    goal: dict | None = None,
    story_components: dict | None = None,
    coord_map: str = "",
) -> tuple[str, list[str]]:
    """Return (state, missing_items) where state is 'done', 'accessible', or 'blocked'."""
    if checked:
        return "done", []

    missing: list[str] = []
    comps = story_components if isinstance(story_components, dict) else {}
    progressive = _uses_progressive_areas(goal, counts)
    area = name.split(" - ", 1)[0].strip()

    # 1. Area pass check
    if area in AREA_PASSES:
        idx = AREA_ORDER.index(area)
        if progressive:
            if counts.get(PROGRESSIVE_PASS, 0) < idx:
                need = idx - counts.get(PROGRESSIVE_PASS, 0)
                missing.append(f"{PROGRESSIVE_PASS} ×{idx}" if need > 1 else f"{PROGRESSIVE_PASS} (total {idx})")
        else:
            pass_name = AREA_PASSES[area]
            if counts.get(pass_name, 0) < 1:
                missing.append(pass_name)

    # 2. Cave key check (only when the player has seen/uses Experimental Cave Access or is in a cave)
    cave_match = CAVE_RE.search(name) or CAVE_RE.search(coord_map)
    is_cave = cave_match is not None
    if is_cave:
        cave_id = cave_match.group(1).title()
        specific_key = f"{cave_id} Key"
        has_specific = counts.get(specific_key, 0) > 0
        has_global = counts.get(CAVE_ACCESS, 0) > 0
        if not (has_specific or has_global):
            missing.append(CAVE_ACCESS)
        if comps.get("rescue_logic") and cave_id in ("Cave004", "Cave005") and counts.get("Russ Rescued", 0) < 1:
            missing.append("Russ Rescued")

    # 3. Night expeditions
    is_night = name.startswith("Night Expedition -") or "/night" in coord_map.lower()
    if is_night:
        for req in NIGHT_REQS:
            if counts.get(req, 0) < 1:
                missing.append(req)

    # 4. Story-gated treasures
    if comps.get("oatchi_logic") and area == "Sun-Speckled Terrace" and "Temporal Mechanism" in name:
        if counts.get("Oatchi Rush", 0) < 1:
            missing.append("Oatchi Rush")
    if comps.get("onion_logic") and "Unfloatable Boat" in name and not is_cave:
        if counts.get("Blue Onion", 0) < 1:
            missing.append("Blue Onion")

    # 5. Creaturesanity / encounter combat logic (mirrors worlds/pikmin4/__init__.py)
    if category in ("Criaturas", "Creatures") and "Defeat encounter" in name:
        tier = AREA_TIERS.get(area, 2)
        if comps.get("oatchi_logic") and counts.get("Oatchi Rush", 0) < 1:
            missing.append("Oatchi Rush")
        if comps.get("flarlic_logic"):
            req_fl = min(6, tier + (1 if (is_cave or is_night) else 0))
            if counts.get("Flarlic", 0) < req_fl:
                missing.append(f"Flarlic ×{req_fl}")
        if comps.get("onion_logic"):
            if comps.get("randomize_red_onion") and counts.get("Red Onion", 0) < 1:
                missing.append("Red Onion")
            if tier >= 3:
                for onion in ("Yellow Onion", "Blue Onion"):
                    if counts.get(onion, 0) < 1:
                        missing.append(onion)
            if tier >= 5:
                for onion in ("Ice Onion", "Rock Onion"):
                    if counts.get(onion, 0) < 1:
                        missing.append(onion)

    # Deduplicate while preserving order
    dedup = list(dict.fromkeys(missing))
    return ("blocked", dedup) if dedup else ("accessible", [])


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


AREA_NAMES_ES = {
    "AREA001": "Patio soleado",
    "AREA002": "Jardín de recreo",
    "AREA003": "Orillas serenas",
    "AREA004": "Refugio del héroe",
    "AREA006": "Hogar del gigante",
    "AREA010": "Matorral primordial",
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
    ("Oatchi Rush", "Oatchi", "#ffa94d"),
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
    # Prefer exact match on floor/map token first (supports both raw keys and friendly 'Name (Key)' labels)
    for choice in choices:
        cu = choice.upper()
        if cu == target or cu.endswith("/" + target) or cu.endswith("/" + target + ")") or f"({target})" in cu:
            return choice
    # Fallback: match Area prefix (e.g. AREA001 -> Area001/day or Patio soleado (Area001/day))
    for choice in choices:
        cu = choice.upper()
        if cu.startswith(target + "/") or f"({target}/" in cu:
            return choice
    for choice in choices:
        if target in choice.upper():
            return choice
    return None
