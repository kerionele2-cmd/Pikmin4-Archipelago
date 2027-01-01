"""File exchange helpers for the experimental game adapter."""

import json
import os
from collections import Counter
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
import textwrap

SCHEMA_VERSION = 1
EVENT_GOALS = ("rescue_olimar", "olimar_shipwreck", "defeat_louie")


def goal_reached(goal: dict, received) -> bool:
    counts = Counter(item.item for item in received)
    if goal.get("type") == "treasure_hunt":
        token, required = goal.get("token_id"), goal.get("required")
        return type(token) is int and type(required) is int and required > 0 and counts[token] >= required
    if goal.get("type") == "unlock_areas":
        ids = goal.get("item_ids")
        if not isinstance(ids, list) or not ids:
            return False
        required = goal.get("required")
        need = required if (type(required) is int and required > 0) else len(ids)
        return sum(1 for item_id in ids if counts[item_id] > 0) >= need
    if goal.get("type") in ("progressive_areas", "expand_field"):
        item_id, required = goal.get("item_id"), goal.get("required")
        return type(item_id) is int and type(required) is int and required > 0 and counts[item_id] >= required
    # Story goals are in-game events reported by the native game bridge, never AP items.
    if goal.get("type") in EVENT_GOALS:
        return False
    return False


def _wrap_mission_text(text: str, width: int = 36) -> str:
    """Wrap mission text with CRLF line breaks to fit the 4-line card."""
    return "\r\n".join(textwrap.wrap(text, width=width))


def goal_message(goal: dict, lang: str = "es") -> str:
    """Objective text (EN or ES) wrapped for the in-game first-mission card."""
    en = str(lang or "es").lower().startswith("en")
    if not isinstance(goal, dict):
        return _wrap_mission_text(
            "Connect to Archipelago to load this seed's goal." if en
            else "Conecta con Archipelago para cargar el objetivo de esta partida."
        )
    kind = goal.get("type")
    if kind == "treasure_hunt":
        count = goal.get("required")
        if type(count) is int and count > 0:
            return _wrap_mission_text(
                f"AP Goal: collect {count} Treasure Tokens to complete the seed." if en
                else f"Objetivo AP: reúne {count} tesoros (Treasure Token) para completar la partida."
            )
    if kind == "unlock_areas":
        ids = goal.get("item_ids", []) if isinstance(goal.get("item_ids"), list) else []
        req = goal.get("required")
        count = req if (type(req) is int and req > 0) else len(ids)
        if count and len(ids) and count < len(ids):
            return _wrap_mission_text(
                f"AP Goal: unlock {count} of {len(ids)} areas to win." if en
                else f"Objetivo AP: desbloquea {count} de las {len(ids)} áreas de la partida para ganar."
            )
        if count:
            return _wrap_mission_text(
                f"AP Goal: unlock all {count} areas to complete the seed." if en
                else f"Objetivo AP: desbloquea las {count} áreas de la partida para completar el objetivo."
            )
        return _wrap_mission_text(
            "AP Goal: unlock every area pass to complete the seed." if en
            else "Objetivo AP: desbloquea todas las áreas de la partida para completar el objetivo."
        )
    if kind == "progressive_areas":
        count = goal.get("required", 1)
        if type(count) is int and count > 1:
            return _wrap_mission_text(
                f"AP Goal: collect {count} Area Passes to unlock zones and win." if en
                else f"Objetivo AP: consigue {count} Pases de área para desbloquear las zonas y ganar."
            )
        return _wrap_mission_text(
            "AP Goal: collect 1 Area Pass to unlock the next zone and win." if en
            else "Objetivo AP: consigue 1 Pase de área para desbloquear la siguiente zona y ganar."
        )
    if kind == "expand_field":
        return _wrap_mission_text(
            "AP Goal: collect 8 Flarlic to raise your squad cap to 100." if en
            else "Objetivo AP: consigue 8 Flarlic para ampliar tu escuadrón a 100 y completar la partida."
        )
    if kind == "rescue_olimar":
        return _wrap_mission_text(
            "AP Goal: rescue Captain Olimar in Hero's Hideaway to win." if en
            else "Objetivo AP: rescata al Capitán Olimar en Refugio del héroe para ganar."
        )
    if kind == "olimar_shipwreck":
        return _wrap_mission_text(
            "AP Goal: complete Olimar's Shipwreck Tale (15 days) to win." if en
            else "Objetivo AP: completa La odisea de Olimar (15 días) para ganar."
        )
    if kind == "defeat_louie":
        return _wrap_mission_text(
            "AP Goal: defeat Louie in Cavern for a King to win." if en
            else "Objetivo AP: derrota a Louie en Caverna del Rey para ganar."
        )
    return _wrap_mission_text(
        "Complete the configured Archipelago goal for this seed." if en
        else "Completa el objetivo configurado para esta partida de Archipelago."
    )


def write_snapshot(path: Path, data: dict) -> None:
    """Replace a snapshot atomically so readers never see a partial JSON file."""
    write_text_atomic(path, json.dumps(data, ensure_ascii=False, indent=2))


def write_text_atomic(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(content)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def write_native_snapshot(path: Path, snapshot: dict) -> None:
    session = json.dumps(snapshot["session"], ensure_ascii=True, separators=(",", ":"))
    lines = ["P4AP1", session]
    for item in snapshot["items"]:
        lines.append(" ".join(str(item[key]) for key in ("index", "item", "location", "player", "flags")))
    write_text_atomic(path, "\n".join(lines) + "\n")


def native_map_name(path: str) -> str | None:
    """Convert catalog paths to the level names used by Unreal."""
    match = re.match(r"^(Area\d{3}|Cave\d{3}_F\d{2})(?:$|[/.])", path, re.IGNORECASE)
    if match:
        return match.group(1).upper()
    match = re.search(r"(?:^|/)(Cave\d{3}_F\d{2})(?:\.json)?$", path, re.IGNORECASE)
    return match.group(1).upper() if match else None


def _load_real_treasures_by_name() -> dict[str, tuple[str, list[str]]]:
    """Load real OTA code + levels indexed by lowercase English/Spanish name."""
    path = Path(__file__).resolve().parents[1] / "worlds" / "pikmin4" / "real_treasures.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out: dict[str, tuple[str, list[str]]] = {}
    for code, info in (data.get("codes") or {}).items():
        if not isinstance(info, dict):
            continue
        levels = [str(lv).upper() for lv in info.get("levels", [])]
        for key in ("name_en", "name_es"):
            name = str(info.get(key, "")).strip().casefold()
            if name and name not in out:
                out[name] = (str(code).upper(), levels)
    return out


def write_native_catalog(path: Path, session: dict, slot: dict, all_treasures, all_story,
                         world_checks_by_id: dict | None = None) -> None:
    """Export unambiguous matches to locations.native (enriching missing OTA codes from real_treasures.json)."""
    real_by_name = _load_real_treasures_by_name()
    treasures = []
    for t in all_treasures:
        level = native_map_name(t.get("map", ""))
        name = str(t.get("treasure_id", "")).upper()
        if not name and t.get("name"):
            match = real_by_name.get(str(t["name"]).strip().casefold())
            if match:
                name, levels = match
                if not level and len(levels) == 1:
                    level = levels[0]
        treasures.append((level, name, t["id"], t.get("position")))
    counts = Counter((level, name) for level, name, _, _ in treasures if level and name)
    global_counts = Counter(name for level, name, _, _ in treasures if level and name)
    rescues = [(native_map_name(t.get("map", "")), t["id"], t.get("position")) for t in all_story
               if t.get("kind") in ("castaway", "leafling")]
    active_treasures = {t["id"] for t in slot.get("treasures", [])}
    active_story = {t["id"] for t in slot.get("story_markers", [])}
    rows = ["P4LOC1", json.dumps(session, ensure_ascii=True, separators=(",", ":"))]
    for level, name, location, pos in treasures:
        if location not in active_treasures or not level or not re.fullmatch(r"[A-Z0-9_]+", name):
            continue
        if global_counts[name] == 1:
            rows.append(f"T * {name} {location}")
        elif counts[level, name] == 1:
            rows.append(f"T {level} {name} {location}")
        elif isinstance(pos, dict) and isinstance(pos.get("x"), (int, float)) and isinstance(pos.get("y"), (int, float)):
            rows.append(f"T {level} {name} {location} {float(pos['x']):.1f} {float(pos['y']):.1f}")
        else:
            rows.append(f"T {level} {name} {location}")
    for level, location, pos in rescues:
        if level and location in active_story:
            if isinstance(pos, dict) and isinstance(pos.get("x"), (int, float)) and isinstance(pos.get("y"), (int, float)):
                rows.append(f"R {level} * {location} {float(pos['x']):.1f} {float(pos['y']):.1f}")
            else:
                rows.append(f"R {level} * {location}")
    if world_checks_by_id:
        cat_codes = {
            "encounters": "C",
            "breakables": "B",
            "mechanisms": "M",
            "discoveries": "D",
        }
        for wc_id in slot.get("world_check_ids", []):
            marker = world_checks_by_id.get(wc_id)
            if not marker:
                continue
            kind = cat_codes.get(marker.get("category"))
            if not kind:
                continue
            level = native_map_name(marker.get("map", ""))
            if not level:
                continue
            mtype = "*" if kind == "C" else (re.sub(r"[^A-Za-z0-9_-]", "", str(marker.get("type", ""))) or "*")
            pos = marker.get("position")
            if isinstance(pos, dict) and isinstance(pos.get("x"), (int, float)) and isinstance(pos.get("y"), (int, float)):
                rows.append(f"{kind} {level} {mtype} {wc_id} {float(pos['x']):.1f} {float(pos['y']):.1f}")
            else:
                rows.append(f"{kind} {level} {mtype} {wc_id}")
    for amount in slot.get("sparklium_milestones", []):
        amt = int(amount)
        if amt >= 100 and amt <= 13000 and amt % 100 == 0:
            loc_id = 0x504BA300 + (amt // 100 - 1)
            rows.append(f"S * {amt} {loc_id}")
    write_text_atomic(path, "\n".join(rows) + "\n")


def write_native_treasure_items(path: Path) -> None:
    """Export mapping of AP Treasure item IDs to game OTA codes for native delivery."""
    data_path = Path(__file__).resolve().parents[1] / "worlds" / "pikmin4" / "real_treasures.json"
    if not data_path.is_file():
        return
    try:
        catalog = json.loads(data_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    codes_map = catalog.get("codes") or {}
    codes = sorted(codes_map.keys())
    item_base = 0x504B4000 + 0x300
    rows = ["P4TR1"]
    for idx, code in enumerate(codes):
        clean = str(code).upper()
        if re.fullmatch(r"[A-Z0-9_]+", clean):
            info = codes_map.get(code)
            spark = int(info.get("sparklium", 0)) if isinstance(info, dict) and str(info.get("sparklium", "")).isdigit() else 0
            rows.append(f"{item_base + idx} {clean} {spark}")
    write_text_atomic(path, "\n".join(rows) + "\n")


def read_checks(path: Path, session: dict, valid_ids: set[int]) -> tuple[set[int], bool] | None:
    """Read the game's full check history for this session, if available."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION or data.get("session") != session:
        return None
    checks = data.get("checked_locations")
    goal = data.get("goal", False)
    if not isinstance(checks, list) or type(goal) is not bool:
        return None
    if any(type(value) is not int or value not in valid_ids for value in checks):
        return None
    return set(checks), goal
