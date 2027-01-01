"""Pure-Python deterministic Pikmin 4 v2.0.0 map & table patcher.

Replaces the external Node.js + esbuild + DandoriDesktop + P4UassetEditor
pipeline so randomized maps, stat tables, tutorial skips, and button prompts
build 100% in-process inside both source runs and the frozen Windows launcher.

Every actor template is extracted read-only from the player's own RomFS,
keeping transforms, GeneratorIDs, and debug IDs intact so swapped creatures
carry valid class-specific ActorSerializeParameter blobs.
"""

from __future__ import annotations

import copy
import hashlib
import random
import re
import struct
from typing import Any

try:
    from tools.dandori_rules import BOSS_NAMES, NIGHT_NAMES
except ImportError:
    from dandori_rules import BOSS_NAMES, NIGHT_NAMES

TEKI_TABLE = "Core/GActor/DT_TekiParameter.uasset"
OTAKARA_TABLE = "Core/GActor/DT_OtakaraParameter.uasset"
SHOP_TABLE = "Core/Shop/DT_Shop.uasset"

PLACEMENTS_RE = re.compile(
    r"Maps/(?:Main/Area/Area\d{3}|Madori/Cave/Cave\d{3}/Cave\d{3}_F\d\d)"
    r"/ActorPlacementInfo/AP_(Area\d{3}|Cave\d{3}_F\d\d)_P_"
    r"(Hero_)?(Objects|Teki)(_Day|_Night)?\.uasset"
)

_TEKI_REF_RE = re.compile(r"/Placeables/Teki/G([A-Za-z0-9_]+)\.G\1_C$")
_ONYON_REF_RE = re.compile(r"/Placeables/Objects/Onyon/GOnyon([A-Za-z0-9_]+)\.GOnyon\1_C$")
_CLASS_SHORT_RE = re.compile(r"/G([A-Za-z0-9_]+)\.G\1_C$")
_SKIP_CREATURE_SWAPS = frozenset({"ActorSpawner", "DodoroEgg"})
_BOSS_SET = frozenset(BOSS_NAMES)
_NIGHT_SET = frozenset(NIGHT_NAMES)
_TEMPLATE_FIELDS = ("SoftRefActorClass", "ActorVersion", "ExploreRateType", "ActorSerializeParameter")

_OBJECT_SWAP_NAMES = frozenset({
    "BikkuriGikuPlant", "BikkuriKinokoPlant", "Ooinu", "Hikarikinoko",
    "StickyFloor", "StickyFloor175uu", "StickyFloor525uu",
    "Mush", "Komush", "KomushS", "KomushL",
    "PoisonKomush", "PoisonKomushS", "PoisonKomushL",
    "StickyMush", "StickyMushB", "StickyMushC", "StickyMushPoison",
    "ExcavationS", "ExcavationM", "ExcavationL",
})

_GIMMICK_SWAP_NAMES = frozenset({
    "CrackPotL", "CrackPotLAnother", "CrackPotS", "CrackPotSAnother",
    "CrackPlanter", "CrushJelly_S", "CrushJelly_M", "CrushJelly_L",
})

_HAZARD_SWAP_NAMES = frozenset({
    "FireFloor175uu", "FireFloor350uu", "FireFloor525uu",
    "Hiba", "HibaBubble", "HibaDenki", "HibaIce", "HibaPoison", "HibaWater",
    "Komush", "KomushS", "KomushL",
    "Mush", "MushS", "MushL",
    "PoisonKomush", "PoisonKomushS", "PoisonKomushL",
    "PoisonMush", "PoisonMushS",
    "StickyFloor", "StickyFloor175uu", "StickyFloor525uu",
    "StickyFloorFew", "StickyFloorPoison", "StickyFloorPoisonFew",
    "StickyMush", "StickyMushB", "StickyMushC", "StickyMushPoison",
})

_HAZARD_BAN_NAMES = frozenset({
    "Charcoal",
    "StickyFloorPartsMadori",
    "StickyFloorPartsOtaS",
    "StickyFloorPartsOtaB",
})

_NON_DROP_NAMES = frozenset({
    "ActorSpawner", "Kajiokoshi", "KinoKajiokoshi",
    "MarigumoNet", "MarigumoNet_Low",
    "PopPlaceActor", "GenericPoolActor",
})

_TREASURE_BAN_NAMES = frozenset({
    "OtaPocketWatch", "OtaBankCardC", "OtaPinBadgeE",
})

_PIKMIN_DROP_ASSETS = (
    "/Game/Carrot4/Placeables/Pikmin/GPikminRed.GPikminRed_C",
    "/Game/Carrot4/Placeables/Pikmin/GPikminBlue.GPikminBlue_C",
    "/Game/Carrot4/Placeables/Pikmin/GPikminYellow.GPikminYellow_C",
    "/Game/Carrot4/Placeables/Pikmin/GPikminRock.GPikminRock_C",
    "/Game/Carrot4/Placeables/Pikmin/GPikminWing.GPikminWing_C",
    "/Game/Carrot4/Placeables/Pikmin/GPikminPurple.GPikminPurple_C",
    "/Game/Carrot4/Placeables/Pikmin/GPikminWhite.GPikminWhite_C",
    "/Game/Carrot4/Placeables/Pikmin/GPikminIce.GPikminIce_C",
)
_PIKMIN_IDS = (0, 1, 2, 3, 4, 5, 6, 7)

_MISC_DROP_ASSETS = (
    "/Game/Carrot4/Placeables/Items/GBomb.GBomb_C",
    "/Game/Carrot4/Placeables/Items/GIceBomb.GIceBomb_C",
    "/Game/Carrot4/Placeables/Items/GHoney.GHoney_C",
    "/Game/Carrot4/Placeables/Items/GHotExtract.GHotExtract_C",
    "/Game/Carrot4/Placeables/Items/GDogFood.GDogFood_C",
    "/Game/Carrot4/Placeables/WorkObjects/Shizai/GPiecePick.GPiecePick_C",
)

_STARTING_LEVELS = (
    "Cave001_F00", "Cave002_F00", "Cave004_F00", "Cave005_F00", "Cave006_F00",
    "Cave007_F00", "Cave009_F00", "Cave010_F00", "Cave011_F00", "Cave012_F00",
    "Cave013_F00", "Cave014_F00", "Cave018_F00", "Cave019_F00", "Cave021_F00",
    "Cave022_F00", "Cave023_F00", "Cave024_F00", "Cave025_F00", "Cave026_F00",
)

_PORTAL_DESTINATIONS = (
    "Area001", "Area002", "Area003", "Area004", "Area006", "Area010", "Area500",
    "Cave001_F00", "Cave002_F00", "Cave002_F01", "Cave004_F00", "Cave004_F01",
    "Cave005_F00", "Cave005_F01", "Cave006_F00", "Cave006_F01", "Cave006_F02", "Cave006_F03",
    "Cave007_F00", "Cave007_F01", "Cave007_F02", "Cave007_F03", "Cave009_F00",
    "Cave010_F00", "Cave010_F01", "Cave010_F02", "Cave010_F03", "Cave010_F04", "Cave010_F05",
    "Cave011_F00", "Cave011_F01", "Cave011_F02", "Cave011_F03",
    "Cave012_F00", "Cave012_F01", "Cave012_F02",
    "Cave013_F00", "Cave013_F01", "Cave013_F02", "Cave013_F04",
    "Cave014_F00", "Cave014_F01", "Cave014_F02", "Cave014_F03", "Cave014_F04",
    "Cave018_F00", "Cave018_F01", "Cave018_F02",
    "Cave019_F00", "Cave019_F01", "Cave019_F02", "Cave019_F03", "Cave019_F04",
    "Cave021_F00", "Cave021_F01", "Cave021_F02", "Cave021_F03",
    "Cave022_F00", "Cave022_F01", "Cave022_F02", "Cave022_F03",
    "Cave023_F00", "Cave023_F01", "Cave023_F02", "Cave023_F03", "Cave023_F04",
    "Cave024_F00", "Cave024_F01", "Cave024_F02", "Cave024_F03", "Cave024_F04",
    "Cave025_F00", "Cave026_F00", "Cave026_F01", "Cave026_F02",
    "Cave033_F00", "Cave033_F01",
)

_FINAL_FLOORS = frozenset({
    "Cave001_F00", "Cave002_F01", "Cave004_F01", "Cave005_F01", "Cave006_F03",
    "Cave007_F03", "Cave009_F00", "Cave010_F05", "Cave011_F03", "Cave012_F02",
    "Cave013_F04", "Cave014_F04", "Cave016_F18", "Cave018_F02", "Cave019_F04",
    "Cave021_F03", "Cave022_F03", "Cave023_F04", "Cave024_F04", "Cave025_F00",
    "Cave026_F02",
})

_OVERWORLD_PORTALS = (
    ("Area001", 10), ("Area001", 21), ("Area001", 4), ("Area001", 9), ("Area001", 2), ("Area001", 7),
    ("Area002", 50), ("Area002", 58), ("Area002", 51), ("Area002", 54),
    ("Area003", 51), ("Area003", 53), ("Area003", 52), ("Area003", 55), ("Area003", 50),
    ("Area004", 51), ("Area004", 54),
    ("Area006", 50), ("Area006", 53), ("Area006", 52),
    ("Area010", 50), ("Area010", 53), ("Area010", 56), ("Area010", 51),
)

_ENTRANCE_PAIR_MAPS = frozenset({"Cave004_F01", "Cave009_F00", "Cave022_F03", "Cave014_F04"})
_LONG_GEN_VERSIONS = frozenset({8626647418, 8626647626})


# ---------------------------------------------------------------------------
# Low-level UE binary helpers matching DandoriDesktop's reading/constructing.js
# ---------------------------------------------------------------------------

def _read_ascii(buf: bytes, idx: int) -> tuple[str, int]:
    if idx + 4 > len(buf):
        raise ValueError("Truncated string length")
    ln = struct.unpack_from("<i", buf, idx)[0]
    idx += 4
    if ln <= 0:
        return "", idx
    if ln > 4096 or idx + ln > len(buf):
        raise ValueError(f"Invalid string length {ln} at {idx}")
    raw = buf[idx:idx + ln - 1]
    return raw.decode("ascii", errors="strict"), idx + ln


def _write_ascii(text: str) -> bytes:
    enc = text.encode("ascii") + b"\x00"
    return struct.pack("<i", len(enc)) + enc


def _parse_inv_slot(buf: bytes, idx: int) -> tuple[dict[str, Any], int]:
    slot_id = struct.unpack_from("<Q", buf, idx)[0]
    idx += 8
    min_d, max_d, chance, b_reg = struct.unpack_from("<IIfI", buf, idx)
    idx += 16
    has_cond = struct.unpack_from("<I", buf, idx)[0]
    idx += 4
    cond_raw = b""
    if has_cond == 1:
        cond_start = idx
        idx += 5  # u8 dropCondition + i32 dropCondInt
        _, idx = _read_ascii(buf, idx)
        idx += 1  # DropCondDemo
        cond_raw = bytes(buf[cond_start:idx])
    asset_name, idx = _read_ascii(buf, idx)
    custom_param, idx = _read_ascii(buf, idx)
    custom_float = struct.unpack_from("<f", buf, idx)[0]
    idx += 4
    perm_flag = struct.unpack_from("<H", buf, idx)[0]
    idx += 2
    b_terr = struct.unpack_from("<I", buf, idx)[0]
    idx += 4
    terr_raw = b""
    if b_terr:
        terr_raw = bytes(buf[idx:idx + 20])
        idx += 20
    return {
        "id": slot_id,
        "min": min_d,
        "max": max_d,
        "chance": chance,
        "b_reg": b_reg,
        "has_cond": has_cond,
        "cond_raw": cond_raw,
        "asset": asset_name,
        "custom": custom_param,
        "cfloat": custom_float,
        "perm": perm_flag,
        "b_terr": b_terr,
        "terr_raw": terr_raw,
    }, idx


def _encode_inv_slot(slot: dict[str, Any]) -> bytes:
    out = bytearray()
    out += struct.pack("<QIIfI", int(slot["id"]), int(slot["min"]), int(slot["max"]),
                       float(slot["chance"]), int(slot["b_reg"]))
    if slot["has_cond"] == 1 and slot["cond_raw"]:
        out += struct.pack("<I", 1) + slot["cond_raw"]
    else:
        out += struct.pack("<I", 0)
    out += _write_ascii(slot["asset"])
    out += _write_ascii(slot["custom"])
    out += struct.pack("<fHI", float(slot["cfloat"]), int(slot["perm"]), int(slot["b_terr"]))
    if slot["b_terr"] and len(slot["terr_raw"]) == 20:
        out += slot["terr_raw"]
    return bytes(out)


def _new_drop_slot(slot_id: int, asset: str, max_drops: int, game_rule_perm: int = 31) -> dict[str, Any]:
    return {
        "id": slot_id,
        "min": 1,
        "max": max(1, int(max_drops)),
        "chance": 1.0,
        "b_reg": 0,
        "has_cond": 0,
        "cond_raw": b"",
        "asset": asset,
        "custom": "None",
        "cfloat": 0.0,
        "perm": game_rule_perm,
        "b_terr": 0,
        "terr_raw": b"",
    }


def _parse_teki_drops(ai_static: list[int], gen_version: int) -> dict[str, Any] | None:
    buf = bytes(ai_static)
    if len(buf) < 60:
        return None
    try:
        prefix = buf[:20]
        inv_size = struct.unpack_from("<I", buf, 20)[0]
        if inv_size > 64:
            return None
        idx = 24
        slots = []
        for _ in range(inv_size):
            slot, idx = _parse_inv_slot(buf, idx)
            slots.append(slot)
        if struct.unpack_from("<I", buf, idx)[0] != 0xFFFFFFFF:
            return None
        idx += 4
        mid_start = idx
        _, idx = _read_ascii(buf, idx)  # boneName
        idx += 36 + 2 + 4 + 4 + 12  # localOffset, vel, randVel, dropOption, fixedHotExtract, bOverride, overrideInit
        mid_bytes = buf[mid_start:idx]
        id_count = struct.unpack_from("<I", buf, idx)[0]
        if id_count > 64 or idx + 4 + id_count * 8 > len(buf):
            return None
        idx += 4 + id_count * 8
        tail = buf[idx:]
        return {"prefix": prefix, "slots": slots, "mid": mid_bytes, "tail": tail, "id_count": id_count}
    except (ValueError, struct.error):
        return None


def _encode_teki_drops(parsed: dict[str, Any]) -> list[int]:
    out = bytearray(parsed["prefix"])
    slots = parsed["slots"]
    out += struct.pack("<I", len(slots))
    for s in slots:
        out += _encode_inv_slot(s)
    out += struct.pack("<I", 0xFFFFFFFF)
    out += parsed["mid"]
    out += struct.pack("<I", len(slots))
    for s in slots:
        out += struct.pack("<Q", int(s["id"]))
    out += parsed["tail"]
    return list(out)


def _parse_pot_drops(ai_static: list[int]) -> dict[str, Any] | None:
    buf = bytes(ai_static)
    if len(buf) < 8:
        return None
    try:
        inv_size = struct.unpack_from("<I", buf, 0)[0]
        if inv_size > 64:
            return None
        idx = 4
        slots = []
        for _ in range(inv_size):
            slot, idx = _parse_inv_slot(buf, idx)
            slots.append(slot)
        if struct.unpack_from("<I", buf, idx)[0] != 0xFFFFFFFF:
            return None
        idx += 4
        return {"slots": slots, "tail": buf[idx:]}
    except (ValueError, struct.error):
        return None


def _encode_pot_drops(parsed: dict[str, Any]) -> list[int]:
    out = bytearray(struct.pack("<I", len(parsed["slots"])))
    for s in parsed["slots"]:
        out += _encode_inv_slot(s)
    out += struct.pack("<I", 0xFFFFFFFF)
    out += parsed["tail"]
    return list(out)


def _patch_spawner_drop(buf_list: list[int], new_asset: str, rng: random.Random, settings: dict[str, Any]) -> list[int] | None:
    buf = bytes(buf_list)
    if len(buf) < 80:
        return None
    try:
        # 6 bools (24) + 7 floats (28) = 52 bytes
        idx = 52
        _, idx = _read_ascii(buf, idx)  # motionName
        idx += 4 + 12  # bool(1) + spawnLocation(3 floats)
        # At drop asset fields: check bytes structure from Dandori reading.js
        # wait: skip unknown header flags before assetName safely by searching '/Game/'
        game_pos = buf.find(b"/Game/", idx)
        if game_pos < 4 or game_pos > len(buf) - 16:
            return None
        str_start = game_pos - 4
        _, after_str = _read_ascii(buf, str_start)
        custom_str, after_custom = _read_ascii(buf, after_str)
        # Tail after custom_param contains float, u16, etc.; preserve it except swapping asset string
        # and optionally updating spawnInterval / maxAreaNum if tail fits standard layout.
        if "Otakara" in new_asset and rng.random() < 0.25:
            custom_str = "ShoulderBomb"
        new_bytes = buf[:str_start] + _write_ascii(new_asset) + _write_ascii(custom_str) + buf[after_custom:]
        return list(new_bytes)
    except (ValueError, struct.error):
        return None


def _parse_portal_trigger(pt_static: list[int]) -> dict[str, Any] | None:
    buf = bytes(pt_static)
    if len(buf) < 60:
        return None
    try:
        ptype = buf[0]
        pnum = struct.unpack_from("<I", buf, 1)[0]
        idx = 5
        to_level, idx = _read_ascii(buf, idx)
        to_sub, idx = _read_ascii(buf, idx)
        to_portal_id = struct.unpack_from("<I", buf, idx)[0]
        idx += 4
        mid1_start = idx
        idx += 4  # unknown bool
        _, idx = _read_ascii(buf, idx)  # demoPlayParamEnter
        idx += 4
        _, idx = _read_ascii(buf, idx)  # demoPlayParamExit
        idx += 4
        cp_len = struct.unpack_from("<I", buf, idx)[0]
        idx += 4
        if cp_len > 32:
            return None
        for _ in range(cp_len):
            _, idx = _read_ascii(buf, idx)
        mid1 = buf[mid1_start:idx]
        to_base_camp_id = struct.unpack_from("<i", buf, idx)[0]
        idx += 4
        b_init = struct.unpack_from("<I", buf, idx)[0]
        idx += 4
        b_deact = struct.unpack_from("<I", buf, idx)[0]
        idx += 4
        mid2 = buf[idx:idx + 16]  # float + playAnimDist + zeros + pankuzuPriority
        idx += 16
        disable_flags = struct.unpack_from("<I", buf, idx)[0]
        idx += 4
        tail = buf[idx:]
        return {
            "portal_type": ptype,
            "portal_number": pnum,
            "to_level": to_level,
            "to_sub": to_sub,
            "to_portal_id": to_portal_id,
            "mid1": mid1,
            "to_base_camp_id": to_base_camp_id,
            "b_init": b_init,
            "b_deact": b_deact,
            "mid2": mid2,
            "disable_flags": disable_flags,
            "tail": tail,
        }
    except (ValueError, struct.error):
        return None


def _encode_portal_trigger(pt: dict[str, Any]) -> list[int]:
    out = bytearray()
    out += bytes([int(pt["portal_type"])])
    out += struct.pack("<I", int(pt["portal_number"]))
    out += _write_ascii(pt["to_level"])
    out += _write_ascii(pt["to_sub"])
    out += struct.pack("<I", int(pt["to_portal_id"]))
    out += pt["mid1"]
    out += struct.pack("<iII", int(pt["to_base_camp_id"]), int(pt["b_init"]), int(pt["b_deact"]))
    out += pt["mid2"]
    out += struct.pack("<I", int(pt["disable_flags"]))
    out += pt["tail"]
    return list(out)


def _class_short_name(actor: dict[str, Any]) -> str | None:
    ref = actor.get("SoftRefActorClass")
    if not isinstance(ref, dict):
        return None
    path = ref.get("AssetPathName", "")
    m = _CLASS_SHORT_RE.search(path)
    return m.group(1) if m else None


def _seeded_rng(seed: str, salt: str = "") -> random.Random:
    digest = hashlib.sha256(f"{seed}\0{salt}".encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:8], "little"))


def _pick_multiplier(rng: random.Random, bounds: list[int] | tuple[int, int] | None) -> float:
    if not bounds or len(bounds) != 2:
        return 1.0
    lo, hi = int(bounds[0]), int(bounds[1])
    if lo == 100 and hi == 100:
        return 1.0
    return rng.uniform(lo / 100.0, hi / 100.0)


def _scale_value(val: Any, mult: float, minimum: int | float = 1) -> Any:
    if mult == 1.0 or not isinstance(val, (int, float)) or isinstance(val, bool):
        return val
    scaled = val * mult
    if isinstance(val, int):
        return max(int(minimum), int(round(scaled)))
    return max(float(minimum), float(scaled))


def _rand_count(rng: random.Random, lo: int, hi: int, mode: str) -> int:
    hi = max(lo, hi)
    if mode == "lowWeighted" and hi > lo:
        raw = hi / (rng.random() * hi + lo)
        return max(lo, min(hi, int(round(raw))))
    return rng.randint(lo, hi)


def _weighted_choice(rng: random.Random, pool: list[str], weights: dict[str, int]) -> str:
    if len(pool) == 1:
        return pool[0]
    w = [max(0, int(weights.get(name, 1))) for name in pool]
    if sum(w) <= 0:
        return rng.choice(pool)
    return rng.choices(pool, weights=w, k=1)[0]


def _creature_name(actor: dict[str, Any]) -> str | None:
    ref = actor.get("SoftRefActorClass")
    if not isinstance(ref, dict):
        return None
    path = ref.get("AssetPathName", "")
    m = _TEKI_REF_RE.search(path)
    return m.group(1) if m else None


def _onion_name(actor: dict[str, Any]) -> str | None:
    ref = actor.get("SoftRefActorClass")
    if not isinstance(ref, dict):
        return None
    path = ref.get("AssetPathName", "")
    m = _ONYON_REF_RE.search(path)
    return m.group(1) if m else None


def _apply_stat_tables(store, codec, rng: random.Random, settings: dict[str, Any]) -> list[tuple[str, bytes]]:
    changes: list[tuple[str, bytes]] = []

    # DT_TekiParameter
    if TEKI_TABLE in store.files:
        doc = codec.decode_datatable(store.read(store.files[TEKI_TABLE]))
        changed = False
        cw_b = settings.get("creatureWeightMultiplier")
        hp_b = settings.get("healthMultiplier")
        sp_b = settings.get("creatureSparkliumMultiplier")
        spr_b = settings.get("sproutMultiplier")
        frz_b = settings.get("freezeMultiplier")
        frzd_b = settings.get("freezeDamageMultiplier")
        pur_b = settings.get("purpleDirectHitMultiplier")
        poi_b = settings.get("poisonDamageMultiplier")
        for row in doc["rows"].values():
            m = _pick_multiplier(rng, cw_b)
            if m != 1.0:
                for f in ("CarryWeightMin", "CarryWeightMax"):
                    if f in row and row[f] > 0:
                        row[f] = _scale_value(row[f], m, 1)
                        changed = True
            m = _pick_multiplier(rng, hp_b)
            if m != 1.0 and row.get("MaxLife", 0) > 0:
                row["MaxLife"] = _scale_value(row["MaxLife"], m, 1.0)
                changed = True
            m = _pick_multiplier(rng, sp_b)
            if m != 1.0:
                for f in ("Kira", "Poko"):
                    if f in row and row[f] > 0:
                        row[f] = _scale_value(row[f], m, 0)
                        changed = True
            m = _pick_multiplier(rng, spr_b)
            if m != 1.0 and row.get("CarryIncPikmins", 0) > 0:
                row["CarryIncPikmins"] = _scale_value(row["CarryIncPikmins"], m, 1)
                changed = True
            m = _pick_multiplier(rng, frz_b)
            if m != 1.0:
                for f in ("FreezeHit", "FreezeInsideHit"):
                    if f in row and row[f] > 0:
                        row[f] = _scale_value(row[f], m, 0.1)
                        changed = True
            m = _pick_multiplier(rng, frzd_b)
            if m != 1.0 and row.get("FreezeDamageRatio", 0) > 0:
                row["FreezeDamageRatio"] = _scale_value(row["FreezeDamageRatio"], m, 0.1)
                changed = True
            m = _pick_multiplier(rng, pur_b)
            if m != 1.0 and row.get("PurpleDirectHit", 0) > 0:
                row["PurpleDirectHit"] = _scale_value(row["PurpleDirectHit"], m, 0.1)
                changed = True
            m = _pick_multiplier(rng, poi_b)
            if m != 1.0 and row.get("PoisonHit", 0) > 0:
                row["PoisonHit"] = _scale_value(row["PoisonHit"], m, 0.1)
                changed = True
        if changed:
            changes.append((TEKI_TABLE, codec.encode_datatable(doc)))

    # DT_OtakaraParameter
    if OTAKARA_TABLE in store.files:
        tw_b = settings.get("treasureWeightMultiplier")
        if tw_b and (tw_b[0] != 100 or tw_b[1] != 100):
            doc = codec.decode_datatable(store.read(store.files[OTAKARA_TABLE]))
            changed = False
            for row in doc["rows"].values():
                m = _pick_multiplier(rng, tw_b)
                if m != 1.0:
                    for f in ("CarryWeightMin", "CarryWeightMax"):
                        if f in row and row[f] > 0:
                            row[f] = _scale_value(row[f], m, 1)
                            changed = True
            if changed:
                changes.append((OTAKARA_TABLE, codec.encode_datatable(doc)))

    # DT_Shop
    if SHOP_TABLE in store.files:
        pr_b = settings.get("shopMultiplier")
        ul_b = settings.get("shopUnlockMultiplier")
        if (pr_b and (pr_b[0] != 100 or pr_b[1] != 100)) or (ul_b and (ul_b[0] != 100 or ul_b[1] != 100)):
            doc = codec.decode_datatable(store.read(store.files[SHOP_TABLE]))
            changed = False
            for row in doc["rows"].values():
                m = _pick_multiplier(rng, pr_b)
                if m != 1.0 and row.get("Price", 0) > 0:
                    row["Price"] = _scale_value(row["Price"], m, 1)
                    changed = True
                m = _pick_multiplier(rng, ul_b)
                if m != 1.0 and row.get("UnlockTP", 0) > 0:
                    row["UnlockTP"] = _scale_value(row["UnlockTP"], m, 0)
                    changed = True
            if changed:
                changes.append((SHOP_TABLE, codec.encode_datatable(doc)))

    return changes


def _list_placement_files(store, areas: list[str] | None) -> list[str]:
    area_set = set(areas) if areas else None
    out: list[str] = []
    for path in sorted(store.files):
        m = PLACEMENTS_RE.fullmatch(path)
        if not m or m.group(1) == "Area011":
            continue
        if area_set is not None and m.group(1) not in area_set:
            continue
        out.append(path)
    return out


def _pick_creature_for_drop(
    rng: random.Random,
    is_night: bool,
    is_overworld: bool,
    settings: dict[str, Any],
    all_teki: list[str],
    boss_pool: list[str],
    common_pool: list[str],
    night_pool: list[str],
    weights: dict[str, int],
) -> str | None:
    if is_night and night_pool and rng.random() <= 0.85:
        pool = night_pool
    elif settings.get("allBosses") and boss_pool:
        pool = boss_pool
    elif not settings.get("bossesCanDrop"):
        pool = common_pool or all_teki
    elif rng.random() < (float(settings.get("bossDropChance", 15)) / 100.0):
        pool = all_teki
    elif settings.get("retainNonBosses") and common_pool:
        pool = common_pool
    else:
        pool = all_teki
    if is_overworld and settings.get("noOverworldSnowfake", True):
        filtered = [c for c in pool if c not in ("Snowfake", "Yukimushi")]
        if filtered:
            pool = filtered
    pool = [c for c in pool if c not in _NON_DROP_NAMES and weights.get(c, 1) > 0]
    if not pool:
        return None
    return _weighted_choice(rng, pool, weights)


def _mutate_drop_slots(
    slots: list[dict[str, Any]],
    rng: random.Random,
    settings: dict[str, Any],
    is_creature: bool,
    is_pot_or_obj: bool,
    is_night: bool,
    is_overworld: bool,
    is_hero: bool,
    actor_short: str,
    teki_assets: dict[str, str],
    treasure_assets: list[str],
    ship_part_assets: list[str],
    all_teki: list[str],
    boss_pool: list[str],
    common_pool: list[str],
    night_pool: list[str],
    weights: dict[str, int],
    rand_mode: str,
    next_id_base: int = 1,
) -> bool:
    changed = False
    rand_drops = bool(settings.get("randEnemyDrops") if is_creature else settings.get("randObjectDrops"))
    all_drop = bool(settings.get("allCreaturesDrop") if is_creature else settings.get("allObjectsDrop"))
    drop_chance_pct = float(settings.get("creatureDropChance", 25) if is_creature else settings.get("objectDropChance", 25))
    max_drops = max(1, int(settings.get("randMaxDrops", 3)))
    drop_limit_max = max(1, int(settings.get("dropLimitMax", 3)))
    retain_wild = bool(settings.get("retainWildPikmin", True))

    if rand_drops:
        for slot in slots:
            asset = slot.get("asset", "")
            short = asset.split(".")[-1].lstrip("G").removesuffix("_C") if asset else ""
            if "/Placeables/Teki/" in asset:
                pick = _pick_creature_for_drop(rng, is_night, is_overworld, settings, all_teki, boss_pool, common_pool, night_pool, weights)
                if pick and pick in teki_assets:
                    slot["asset"] = teki_assets[pick]
                    slot["max"] = max_drops
                    changed = True
            elif "/Placeables/Objects/Otakara/" in asset:
                tpool = ship_part_assets if (is_hero and ship_part_assets) else treasure_assets
                if tpool:
                    slot["asset"] = rng.choice(tpool)
                    changed = True
            elif short.startswith("Pikmin") and not retain_wild:
                slot["asset"] = rng.choice(_PIKMIN_DROP_ASSETS)
                changed = True
            elif short in ("Honey", "PiecePick", "HotExtract") and is_pot_or_obj:
                if rng.random() <= 0.4:
                    pick = _pick_creature_for_drop(rng, is_night, is_overworld, settings, all_teki, boss_pool, common_pool, night_pool, weights)
                    if pick and pick in teki_assets:
                        slot["asset"] = teki_assets[pick]
                        slot["max"] = max_drops
                        changed = True
                else:
                    pool = _MISC_DROP_ASSETS + (_PIKMIN_DROP_ASSETS if rng.random() < 0.4 else ())
                    slot["asset"] = rng.choice(pool)
                    slot["max"] = max_drops
                    changed = True
            elif short == "PiecePick":
                if rng.random() < 0.6:
                    slot["max"] = rng.randint(4, 9)
                else:
                    pick = _pick_creature_for_drop(rng, is_night, is_overworld, settings, all_teki, boss_pool, common_pool, night_pool, weights)
                    if pick and pick in teki_assets:
                        slot["asset"] = teki_assets[pick]
                        slot["max"] = max_drops
                changed = True
            elif short in ("Honey", "HotExtract") and is_creature and "Egg" not in actor_short and rng.random() < 0.8:
                pick = _pick_creature_for_drop(rng, is_night, is_overworld, settings, all_teki, boss_pool, common_pool, night_pool, weights)
                if pick and pick in teki_assets:
                    slot["asset"] = teki_assets[pick]
                    slot["max"] = max_drops
                    changed = True
            elif not is_night and short == "HikariStation":
                if rng.random() <= 0.65:
                    pick = _pick_creature_for_drop(rng, is_night, is_overworld, settings, all_teki, boss_pool, common_pool, night_pool, weights)
                    if pick and pick in teki_assets:
                        slot["asset"] = teki_assets[pick]
                        slot["max"] = max_drops
                        changed = True
                else:
                    slot["asset"] = rng.choice(_MISC_DROP_ASSETS)
                    slot["max"] = max_drops
                    changed = True
            if slot["chance"] <= 0.4:
                slot["chance"] = min(1.0, slot["chance"] + 0.3)
                changed = True
            if slot["min"] > slot["max"]:
                slot["min"] = slot["max"]
                changed = True

    if all_drop and rng.random() < (drop_chance_pct / 100.0):
        target_size = _rand_count(rng, 1, drop_limit_max, rand_mode)
        cur_id = max([int(s["id"]) for s in slots if int(s["id"]) < 0xFFFFFFFFFFFF0000] or [next_id_base])
        while len(slots) < target_size:
            cur_id += 1
            use_misc = (
                ("Egg" in actor_short or "Komush" in actor_short or "Mush" in actor_short or "CrackP" in actor_short)
                and rng.random() < 0.35
            ) or ("Gate" in actor_short and rng.random() < 0.7)
            if use_misc:
                pool = _MISC_DROP_ASSETS + (_PIKMIN_DROP_ASSETS if rng.random() < 0.3 else ())
                new_asset = rng.choice(pool)
            else:
                pick = _pick_creature_for_drop(rng, is_night, is_overworld, settings, all_teki, boss_pool, common_pool, night_pool, weights)
                if not pick or pick not in teki_assets:
                    break
                new_asset = teki_assets[pick]
            slot_id = 0xFFFFFFFFFFFFFFFF if is_pot_or_obj and not is_creature else cur_id
            slots.append(_new_drop_slot(slot_id, new_asset, max_drops))
            changed = True

    return changed


def build_pure_dandori_changes(
    store,
    codec,
    seed: str,
    settings: dict[str, Any],
    areas: list[str] | None = None,
) -> list[tuple[str, bytes]]:
    """Apply deterministic Dandori-compatible randomization directly on RomFS assets."""
    rng = _seeded_rng(seed, "dandori")
    changes: list[tuple[str, bytes]] = []
    changes.extend(_apply_stat_tables(store, codec, rng, settings))

    rand_creatures = bool(settings.get("randCreatures"))
    rand_objects = bool(settings.get("randObjects"))
    rand_portals = bool(settings.get("randPortals"))
    rand_overworld_only = bool(settings.get("randOverworldOnly"))
    rand_disabled = bool(settings.get("randDisabled"))
    retain_exits = bool(settings.get("retainExits", True))
    objects_lfl = bool(settings.get("objectsLfL"))
    hazards_lfl = bool(settings.get("hazardsLfL"))
    force_caves = bool(settings.get("forceCaves"))
    exclude_gates = bool(settings.get("excludeGates"))
    gates_drop = bool(settings.get("gatesDrop"))
    rand_material_piles = int(settings.get("randMaterialPiles", 0))
    retain_wild_pikmin = bool(settings.get("retainWildPikmin", True))
    retain_spawners = bool(settings.get("retainSpawners"))
    rand_enemy_drops = bool(settings.get("randEnemyDrops"))
    all_creatures_drop = bool(settings.get("allCreaturesDrop"))
    rand_object_drops = bool(settings.get("randObjectDrops"))
    all_objects_drop = bool(settings.get("allObjectsDrop"))
    rand_gen_nums = bool(settings.get("randGenerateNums"))
    rand_boss_nums = bool(settings.get("randBossGenerateNums"))
    rand_gen_limit = max(1, int(settings.get("randGenerateNumLimit", 4)))
    rand_boss_limit = max(1, int(settings.get("randBossGenerateNumLimit", 2)))
    retain_non_bosses = bool(settings.get("retainNonBosses"))
    retain_bosses = bool(settings.get("retainBosses"))
    all_bosses = bool(settings.get("allBosses"))
    no_overworld_snowfake = bool(settings.get("noOverworldSnowfake", True))
    rand_night = bool(settings.get("randomiseNight", True))
    rand_mode = str(settings.get("randIntFunction", "even"))
    weights: dict[str, int] = dict(settings.get("weights") or {})
    rebirth_interval = int(settings.get("rebirthInterval", 0))
    rand_all_onions = bool(settings.get("randAllOnions"))
    retain_ost_onions = bool(settings.get("retainOSTOnions", True))

    need_drops = any((rand_enemy_drops, all_creatures_drop, rand_object_drops, all_objects_drop, gates_drop, retain_spawners))
    need_placements = any((
        rand_creatures,
        rand_objects,
        rand_portals,
        need_drops,
        rand_gen_nums,
        rand_boss_nums,
        rebirth_interval > 0,
        rand_all_onions,
    ))
    if not need_placements:
        return changes

    # Always scan all placement files for templates when swapping across areas;
    # only mutate files matching `areas`.
    all_files = _list_placement_files(store, None)
    target_files = set(_list_placement_files(store, areas)) if areas is not None else set(all_files)
    decoded: dict[str, dict[str, Any]] = {}
    teki_templates: dict[str, dict[str, Any]] = {}
    teki_assets: dict[str, str] = {}
    onion_templates: dict[str, dict[str, Any]] = {}
    object_templates: dict[str, dict[str, Any]] = {}
    hazard_templates: dict[str, dict[str, Any]] = {}
    gate_templates: dict[str, dict[str, Any]] = {}
    treasure_assets_set: set[str] = set()
    ship_part_assets_set: set[str] = set()

    for path in all_files:
        doc = codec.decode_asset(store.read(store.files[path]))
        if path in target_files:
            decoded[path] = doc
        agl = doc["props"].get("ActorGeneratorList")
        if not isinstance(agl, list):
            continue
        for actor in agl:
            ref = actor.get("SoftRefActorClass")
            ref_path = ref.get("AssetPathName", "") if isinstance(ref, dict) else ""
            if not ref_path:
                continue
            cname = _creature_name(actor)
            if cname and cname not in _SKIP_CREATURE_SWAPS and cname not in teki_templates:
                if all(k in actor for k in _TEMPLATE_FIELDS):
                    teki_templates[cname] = {k: copy.deepcopy(actor[k]) for k in _TEMPLATE_FIELDS}
                    teki_assets[cname] = ref_path
            oname = _onion_name(actor)
            if oname and oname != "CarryBoost" and oname not in onion_templates:
                if all(k in actor for k in _TEMPLATE_FIELDS):
                    onion_templates[oname] = {k: copy.deepcopy(actor[k]) for k in _TEMPLATE_FIELDS}
            sname = _class_short_name(actor)
            if not sname:
                continue
            if (sname in _OBJECT_SWAP_NAMES or sname in _GIMMICK_SWAP_NAMES) and sname not in object_templates:
                if all(k in actor for k in _TEMPLATE_FIELDS):
                    object_templates[sname] = {k: copy.deepcopy(actor[k]) for k in _TEMPLATE_FIELDS}
            if sname in _HAZARD_SWAP_NAMES and sname not in _HAZARD_BAN_NAMES and sname not in hazard_templates:
                if all(k in actor for k in _TEMPLATE_FIELDS):
                    hazard_templates[sname] = {k: copy.deepcopy(actor[k]) for k in _TEMPLATE_FIELDS}
            if sname.startswith("VarGate") and sname not in gate_templates:
                if all(k in actor for k in _TEMPLATE_FIELDS):
                    gate_templates[sname] = {k: copy.deepcopy(actor[k]) for k in _TEMPLATE_FIELDS}
            if "/Placeables/Objects/Otakara/" in ref_path and sname not in _TREASURE_BAN_NAMES:
                if "OtaHeroParts" in sname:
                    ship_part_assets_set.add(ref_path)
                else:
                    treasure_assets_set.add(ref_path)

    all_teki = sorted(teki_templates.keys())
    boss_pool = [c for c in all_teki if c in _BOSS_SET]
    common_pool = [c for c in all_teki if c not in _BOSS_SET]
    night_pool = [c for c in all_teki if c in _NIGHT_SET]
    onion_pool = sorted(onion_templates.keys())
    hazard_pool = sorted(hazard_templates.keys())
    gate_pool = sorted(gate_templates.keys())
    treasure_assets = sorted(treasure_assets_set)
    ship_part_assets = sorted(ship_part_assets_set)

    # Combined swap pool for non-LfL object randomization
    obj_only_templates: dict[str, dict[str, Any]] = {}
    obj_only_templates.update(object_templates)
    obj_only_templates.update(hazard_templates)
    obj_full_templates: dict[str, dict[str, Any]] = dict(obj_only_templates)
    if all_bosses and boss_pool:
        for k in boss_pool:
            obj_full_templates[k] = teki_templates[k]
    elif retain_non_bosses and common_pool:
        for k in common_pool:
            obj_full_templates[k] = teki_templates[k]
    else:
        obj_full_templates.update(teki_templates)
    obj_lfl_pool = sorted(obj_only_templates.keys())
    obj_full_pool = sorted(obj_full_templates.keys())

    # Deterministic onion color shuffle (excluding Flarlic / CarryBoost)
    onion_map: dict[str, str] = {}
    if rand_all_onions and len(onion_pool) > 1:
        shuffled = list(onion_pool)
        rng.shuffle(shuffled)
        onion_map = dict(zip(onion_pool, shuffled))

    # Deterministic portal pools (process overworld Area* before Cave* so retainExits knows origins)
    starting_pool = list(_STARTING_LEVELS)
    rng.shuffle(starting_pool)
    dest_pool = list(_PORTAL_DESTINATIONS)
    rng.shuffle(dest_pool)
    overworld_exit_pool = list(_OVERWORLD_PORTALS)
    rng.shuffle(overworld_exit_pool)
    overworld_links: dict[str, tuple[str, int]] = {}

    ordered_files = sorted(
        target_files,
        key=lambda p: (0 if "/Area/" in p else 1, p),
    )

    for path in ordered_files:
        doc = decoded.get(path)
        if not doc:
            continue
        agl = doc["props"].get("ActorGeneratorList")
        if not isinstance(agl, list) or not agl:
            continue
        m = PLACEMENTS_RE.fullmatch(path)
        map_name = m.group(1) if m else ""
        is_hero = bool(m and m.group(2))
        is_night = bool(m and m.group(4) == "_Night")
        is_overworld = map_name.startswith("Area")
        is_cave = map_name.startswith("Cave")
        file_changed = False

        kept_actors: list[dict[str, Any]] = []
        for actor in agl:
            # Strip cave-clear erase conditions when portals are randomized
            if rand_portals and "/Objects" in path:
                reb = actor.get("RebirthInfo")
                if isinstance(reb, dict) and isinstance(reb.get("EraseCond"), list):
                    if any("Quest_Generator_ClearCave" in str(c) for c in reb["EraseCond"]):
                        file_changed = True
                        continue

            sname = _class_short_name(actor) or ""
            cname = _creature_name(actor)

            # 1. Creature swaps, counts, rebirth, and drops
            if cname and cname not in _SKIP_CREATURE_SWAPS:
                is_boss = cname in _BOSS_SET
                if rand_creatures and (not is_night or rand_night):
                    if is_night and night_pool:
                        pool = night_pool
                    elif all_bosses and boss_pool:
                        pool = boss_pool
                    elif is_boss and retain_bosses and boss_pool:
                        pool = boss_pool
                    elif (not is_boss) and retain_non_bosses and common_pool:
                        pool = common_pool
                    else:
                        pool = all_teki
                    if is_overworld and no_overworld_snowfake:
                        filtered = [c for c in pool if c not in ("Snowfake", "Yukimushi")]
                        if filtered:
                            pool = filtered
                    weighted = [c for c in pool if weights.get(c, 1) > 0]
                    if weighted:
                        target = _weighted_choice(rng, weighted, weights)
                        if target != cname and target in teki_templates:
                            tpl = teki_templates[target]
                            for k in _TEMPLATE_FIELDS:
                                actor[k] = copy.deepcopy(tpl[k])
                            cname = target
                            sname = target
                            is_boss = cname in _BOSS_SET
                            file_changed = True

                gen_info = actor.get("GenerateInfo")
                if isinstance(gen_info, dict) and isinstance(gen_info.get("GenerateNum"), int):
                    if is_boss and rand_boss_nums:
                        new_n = _rand_count(rng, 1, rand_boss_limit, rand_mode)
                        if gen_info["GenerateNum"] != new_n:
                            gen_info["GenerateNum"] = new_n
                            reb = actor.get("RebirthInfo")
                            if isinstance(reb, dict) and isinstance(reb.get("CurrNum"), int):
                                reb["CurrNum"] = new_n
                            file_changed = True
                    elif (not is_boss) and rand_gen_nums:
                        new_n = _rand_count(rng, 1, rand_gen_limit, rand_mode)
                        if gen_info["GenerateNum"] != new_n:
                            gen_info["GenerateNum"] = new_n
                            reb = actor.get("RebirthInfo")
                            if isinstance(reb, dict) and isinstance(reb.get("CurrNum"), int):
                                reb["CurrNum"] = new_n
                            file_changed = True

                if rebirth_interval > 0:
                    reb = actor.get("RebirthInfo")
                    if isinstance(reb, dict) and isinstance(reb.get("RebirthInterval"), int) and reb["RebirthInterval"] > 0:
                        if reb["RebirthInterval"] != rebirth_interval:
                            reb["RebirthInterval"] = rebirth_interval
                            file_changed = True

                if (rand_enemy_drops or all_creatures_drop) and (not is_night or rand_night):
                    asp = actor.get("ActorSerializeParameter")
                    ai_sec = asp.get("AI") if isinstance(asp, dict) else None
                    ai_st = ai_sec.get("Static") if isinstance(ai_sec, dict) else None
                    if isinstance(ai_st, list) and ai_st:
                        parsed_ai = _parse_teki_drops(ai_st, int(actor.get("GeneratorVersion", 0)))
                        if parsed_ai is not None:
                            if _mutate_drop_slots(
                                parsed_ai["slots"], rng, settings,
                                is_creature=True, is_pot_or_obj=False,
                                is_night=is_night, is_overworld=is_overworld, is_hero=is_hero,
                                actor_short=cname, teki_assets=teki_assets,
                                treasure_assets=treasure_assets, ship_part_assets=ship_part_assets,
                                all_teki=all_teki, boss_pool=boss_pool, common_pool=common_pool,
                                night_pool=night_pool, weights=weights, rand_mode=rand_mode,
                            ):
                                ai_sec["Static"] = _encode_teki_drops(parsed_ai)
                                file_changed = True

            # 1b. ActorSpawner / Tateana drop randomization
            elif (cname == "ActorSpawner" or sname in ("Tateana", "TateanaBaby")) and retain_spawners and (not is_night or rand_night):
                asp = actor.get("ActorSerializeParameter")
                sec_name = "AI" if cname == "ActorSpawner" else "SubAI"
                sec = asp.get(sec_name) if isinstance(asp, dict) else None
                st = sec.get("Static") if isinstance(sec, dict) else None
                if isinstance(st, list) and st:
                    pick = _pick_creature_for_drop(rng, is_night, is_overworld, settings, all_teki, boss_pool, common_pool, night_pool, weights)
                    if pick and pick in teki_assets:
                        patched = _patch_spawner_drop(st, teki_assets[pick], rng, settings)
                        if patched is not None:
                            sec["Static"] = patched
                            file_changed = True

            # 2. Portal randomization (overworld MadoriRuins, cave DownPortal, final-floor DungeonExit)
            if rand_portals and not is_night and sname in ("MadoriRuins", "DownPortal", "DungeonExit"):
                asp = actor.get("ActorSerializeParameter")
                pt_sec = asp.get("PortalTrigger") if isinstance(asp, dict) else None
                pt_st = pt_sec.get("Static") if isinstance(pt_sec, dict) else None
                parsed_pt = _parse_portal_trigger(pt_st) if isinstance(pt_st, list) and pt_st else None
                if parsed_pt and "Cave016" not in parsed_pt["to_level"]:
                    pt_changed = False
                    if retain_exits and sname == "DungeonExit":
                        cave_key = map_name.split("_")[0]
                        origin = overworld_links.get(cave_key)
                        if origin and map_name not in _ENTRANCE_PAIR_MAPS:
                            parsed_pt["to_level"] = origin[0]
                            parsed_pt["to_portal_id"] = origin[1]
                            parsed_pt["to_base_camp_id"] = -1
                            parsed_pt["b_deact"] = 0
                            pt_changed = True
                    if is_overworld and sname == "MadoriRuins":
                        if not starting_pool:
                            starting_pool = list(_STARTING_LEVELS)
                            rng.shuffle(starting_pool)
                        dest = starting_pool.pop(0)
                        parsed_pt["to_level"] = dest
                        parsed_pt["to_base_camp_id"] = -1
                        parsed_pt["to_portal_id"] = 0
                        parsed_pt["b_deact"] = 0
                        overworld_links.setdefault(dest.split("_")[0], (map_name, parsed_pt["portal_number"]))
                        if dest == "Cave014_F00":
                            parsed_pt["disable_flags"] = 0xFFFD  # Blue-only for Submerged Castle
                        elif rand_disabled:
                            flags = 0
                            for bit in range(8):
                                if rng.random() >= 0.5:
                                    flags |= (1 << bit)
                            if flags == 0xFF:
                                flags &= ~(1 << rng.randint(0, 7))
                            parsed_pt["disable_flags"] = flags
                        pt_changed = True
                    elif not rand_overworld_only:
                        if map_name in _FINAL_FLOORS and sname == "DungeonExit" and not (retain_exits and pt_changed):
                            if not overworld_exit_pool:
                                overworld_exit_pool = list(_OVERWORLD_PORTALS)
                                rng.shuffle(overworld_exit_pool)
                            dest_lvl, dest_pid = overworld_exit_pool.pop(0)
                            parsed_pt["to_level"] = dest_lvl
                            parsed_pt["to_portal_id"] = dest_pid
                            parsed_pt["to_base_camp_id"] = -1
                            parsed_pt["b_deact"] = 0
                            pt_changed = True
                        elif sname == "DownPortal":
                            cands = [d for d in dest_pool if d != map_name]
                            if not cands:
                                dest_pool = list(_PORTAL_DESTINATIONS)
                                rng.shuffle(dest_pool)
                                cands = [d for d in dest_pool if d != map_name]
                            dest = cands[0]
                            dest_pool.remove(dest)
                            parsed_pt["to_level"] = dest
                            parsed_pt["to_portal_id"] = 0
                            parsed_pt["to_base_camp_id"] = -1
                            pt_changed = True
                    if pt_changed:
                        pt_sec["Static"] = _encode_portal_trigger(parsed_pt)
                        file_changed = True

            # 3. Objects, Gimmicks, Hazards, Gates, NoraSpawner, BridgeStation
            if rand_objects and (not is_night or rand_night) and sname:
                can_morph_here = is_overworld or is_hero or (is_cave and force_caves)
                if (sname in _OBJECT_SWAP_NAMES or sname in _GIMMICK_SWAP_NAMES) and can_morph_here:
                    if not (sname.startswith("CrushJelly") and is_overworld and not force_caves):
                        pool = obj_lfl_pool if objects_lfl else obj_full_pool
                        tmap = obj_only_templates if objects_lfl else obj_full_templates
                        if is_overworld and no_overworld_snowfake:
                            pool = [k for k in pool if k != "Yukimushi"] or pool
                        if pool:
                            target = rng.choice(pool)
                            if target != sname and target in tmap:
                                tpl = tmap[target]
                                for k in _TEMPLATE_FIELDS:
                                    actor[k] = copy.deepcopy(tpl[k])
                                sname = target
                                file_changed = True
                elif sname in _HAZARD_SWAP_NAMES and sname not in _HAZARD_BAN_NAMES and can_morph_here:
                    if hazards_lfl and hazard_pool:
                        pool, tmap = hazard_pool, hazard_templates
                    else:
                        pool = obj_lfl_pool if objects_lfl else obj_full_pool
                        tmap = obj_only_templates if objects_lfl else obj_full_templates
                    if is_overworld and no_overworld_snowfake:
                        pool = [k for k in pool if k != "Yukimushi"] or pool
                    if pool:
                        target = rng.choice(pool)
                        if target != sname and target in tmap:
                            tpl = tmap[target]
                            for k in _TEMPLATE_FIELDS:
                                actor[k] = copy.deepcopy(tpl[k])
                            sname = target
                            file_changed = True
                elif sname.startswith("VarGate") and not exclude_gates and gate_pool:
                    target = rng.choice(gate_pool)
                    if target != sname and target in gate_templates:
                        tpl = gate_templates[target]
                        for k in _TEMPLATE_FIELDS:
                            actor[k] = copy.deepcopy(tpl[k])
                        sname = target
                        file_changed = True
                elif sname.startswith("NoraSpawner") and not retain_wild_pikmin:
                    asp = actor.get("ActorSerializeParameter")
                    ai_sec = asp.get("AI") if isinstance(asp, dict) else None
                    ai_st = ai_sec.get("Static") if isinstance(ai_sec, dict) else None
                    if isinstance(ai_st, list) and len(ai_st) > 13:
                        ai_st[12] = rng.choice(_PIKMIN_IDS)
                        file_changed = True
                elif sname == "BridgeStation" and rand_material_piles > 0:
                    asp = actor.get("ActorSerializeParameter")
                    ai_sec = asp.get("AI") if isinstance(asp, dict) else None
                    ai_dyn = ai_sec.get("Dynamic") if isinstance(ai_sec, dict) else None
                    if isinstance(ai_dyn, list) and len(ai_dyn) >= 40:
                        cur_n = struct.unpack_from("<i", bytes(ai_dyn), 36)[0]
                        if 0 < cur_n < 500:
                            new_n = rng.randint(cur_n, cur_n + rand_material_piles)
                            ai_dyn[36:40] = list(struct.pack("<i", new_n))
                            file_changed = True

                # Object / Pot / Jelly drops
                if (rand_object_drops or all_objects_drop) and (
                    sname.startswith("CrackP") or sname.startswith("CrushJelly")
                ):
                    asp = actor.get("ActorSerializeParameter")
                    ai_sec = asp.get("AI") if isinstance(asp, dict) else None
                    ai_st = ai_sec.get("Static") if isinstance(ai_sec, dict) else None
                    if isinstance(ai_st, list) and ai_st:
                        parsed_pot = _parse_pot_drops(ai_st)
                        if parsed_pot is not None:
                            if _mutate_drop_slots(
                                parsed_pot["slots"], rng, settings,
                                is_creature=False, is_pot_or_obj=True,
                                is_night=is_night, is_overworld=is_overworld, is_hero=is_hero,
                                actor_short=sname, teki_assets=teki_assets,
                                treasure_assets=treasure_assets, ship_part_assets=ship_part_assets,
                                all_teki=all_teki, boss_pool=boss_pool, common_pool=common_pool,
                                night_pool=night_pool, weights=weights, rand_mode=rand_mode,
                            ):
                                ai_sec["Static"] = _encode_pot_drops(parsed_pot)
                                file_changed = True
                elif gates_drop and sname.startswith("VarGate"):
                    asp = actor.get("ActorSerializeParameter")
                    ai_sec = asp.get("AI") if isinstance(asp, dict) else None
                    ai_st = ai_sec.get("Static") if isinstance(ai_sec, dict) else None
                    if isinstance(ai_st, list) and ai_st:
                        parsed_pot = _parse_pot_drops(ai_st)
                        if parsed_pot is not None:
                            if _mutate_drop_slots(
                                parsed_pot["slots"], rng, settings,
                                is_creature=False, is_pot_or_obj=True,
                                is_night=is_night, is_overworld=is_overworld, is_hero=is_hero,
                                actor_short=sname, teki_assets=teki_assets,
                                treasure_assets=treasure_assets, ship_part_assets=ship_part_assets,
                                all_teki=all_teki, boss_pool=boss_pool, common_pool=common_pool,
                                night_pool=night_pool, weights=weights, rand_mode=rand_mode,
                            ):
                                ai_sec["Static"] = _encode_pot_drops(parsed_pot)
                                file_changed = True

            # 4. Onion color swap (optional)
            if onion_map:
                oname = _onion_name(actor)
                if oname and oname in onion_map:
                    if retain_ost_onions and map_name == "Area010":
                        kept_actors.append(actor)
                        continue
                    target_o = onion_map[oname]
                    if target_o != oname and target_o in onion_templates:
                        tpl = onion_templates[target_o]
                        for k in _TEMPLATE_FIELDS:
                            actor[k] = copy.deepcopy(tpl[k])
                        file_changed = True

            kept_actors.append(actor)

        if file_changed:
            doc["props"]["ActorGeneratorList"] = kept_actors
            changes.append((path, codec.encode_asset(doc)))

    return changes
