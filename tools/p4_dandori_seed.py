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
_SKIP_CREATURE_SWAPS = frozenset({"ActorSpawner", "DodoroEgg"})
_BOSS_SET = frozenset(BOSS_NAMES)
_NIGHT_SET = frozenset(NIGHT_NAMES)
_TEMPLATE_FIELDS = ("SoftRefActorClass", "ActorVersion", "ExploreRateType", "ActorSerializeParameter")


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
                        row[f] = _scale_value(row[f], m, 1)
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

    need_placements = any((
        rand_creatures,
        rand_gen_nums,
        rand_boss_nums,
        rebirth_interval > 0,
        rand_all_onions,
    ))
    if not need_placements:
        return changes

    files = _list_placement_files(store, areas)
    decoded: dict[str, dict[str, Any]] = {}
    teki_templates: dict[str, dict[str, Any]] = {}
    onion_templates: dict[str, dict[str, Any]] = {}

    for path in files:
        doc = codec.decode_asset(store.read(store.files[path]))
        decoded[path] = doc
        agl = doc["props"].get("ActorGeneratorList")
        if not isinstance(agl, list):
            continue
        for actor in agl:
            cname = _creature_name(actor)
            if cname and cname not in _SKIP_CREATURE_SWAPS and cname not in teki_templates:
                if all(k in actor for k in _TEMPLATE_FIELDS):
                    teki_templates[cname] = {k: copy.deepcopy(actor[k]) for k in _TEMPLATE_FIELDS}
            oname = _onion_name(actor)
            if oname and oname != "CarryBoost" and oname not in onion_templates:
                if all(k in actor for k in _TEMPLATE_FIELDS):
                    onion_templates[oname] = {k: copy.deepcopy(actor[k]) for k in _TEMPLATE_FIELDS}

    all_teki = sorted(teki_templates.keys())
    boss_pool = [c for c in all_teki if c in _BOSS_SET]
    common_pool = [c for c in all_teki if c not in _BOSS_SET]
    night_pool = [c for c in all_teki if c in _NIGHT_SET]
    onion_pool = sorted(onion_templates.keys())

    # Deterministic onion color shuffle (excluding Flarlic / CarryBoost)
    onion_map: dict[str, str] = {}
    if rand_all_onions and len(onion_pool) > 1:
        shuffled = list(onion_pool)
        rng.shuffle(shuffled)
        onion_map = dict(zip(onion_pool, shuffled))

    for path in files:
        doc = decoded[path]
        agl = doc["props"].get("ActorGeneratorList")
        if not isinstance(agl, list) or not agl:
            continue
        m = PLACEMENTS_RE.fullmatch(path)
        map_name = m.group(1) if m else ""
        is_night = bool(m and m.group(4) == "_Night")
        is_overworld = map_name.startswith("Area")
        file_changed = False

        for actor in agl:
            # 1. Creature swaps & counts
            cname = _creature_name(actor)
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
                        filtered = [c for c in pool if c != "Snowfake" and c != "Yukimushi"]
                        if filtered:
                            pool = filtered
                    # Only include candidates with positive weight
                    weighted = [c for c in pool if weights.get(c, 1) > 0]
                    if weighted:
                        target = _weighted_choice(rng, weighted, weights)
                        if target != cname and target in teki_templates:
                            tpl = teki_templates[target]
                            for k in _TEMPLATE_FIELDS:
                                actor[k] = copy.deepcopy(tpl[k])
                            cname = target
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

            # 2. Onion color swap (optional)
            if onion_map:
                oname = _onion_name(actor)
                if oname and oname in onion_map:
                    if retain_ost_onions and map_name == "Area010":
                        continue
                    target_o = onion_map[oname]
                    if target_o != oname and target_o in onion_templates:
                        tpl = onion_templates[target_o]
                        for k in _TEMPLATE_FIELDS:
                            actor[k] = copy.deepcopy(tpl[k])
                        file_changed = True

        if file_changed:
            changes.append((path, codec.encode_asset(doc)))

    return changes
