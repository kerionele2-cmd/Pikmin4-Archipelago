"""Experimental Pikmin 4 Archipelago generation prototype."""

import json
from math import ceil
from pathlib import Path
from pkgutil import get_data
import zipfile

from BaseClasses import Item, ItemClassification, Location, Region
from worlds.AutoWorld import WebWorld, World
from worlds.Files import APPatch

from .data import (AREAS, CANDIDATES, CAVES, CAVE_ACCESS, CAVE_PARENT,
                   DANDORI_BATTLES_KEY, DANDORI_CHALLENGES_KEY, DANDORI_SP_BY_CAVE, DANDORI_SP_CAVES, DANDORI_VS_CAVES,
                   EXPLORATION, FILLER, FILLER_ITEMS,
                   FILLER_ITEM_NAMES, FILLER_ITEM_WEIGHTS, GOAL_LOCATION,
                   ITEM_IDS, LOCATION_IDS, NIGHT_CHECKS, OLIMAR_RESCUED, PROGRESSIVE_AREA, REAL_CODE_BY_NAME,
                   SPARKLIUM_AREA_THRESHOLDS, SPARKLIUM_MILESTONES,
                   SST_STORY, STORY_EXTRA, STORY_ITEMS, STORY_MARKERS, TITLE_LOCATION, TREASURES,
                   TREASURE_ITEM_BY_CODE, TREASURE_ITEM_NAMES, TREASURE_TOKEN, VICTORY, WORLD_CHECKS, PASS_NAMES,
                   cave_key, dandori_cave_key, exploration_location_name, sparklium_location_id,
                   sparklium_location_name, story_location_name, treasure_location_name, world_check_name)
from .options import PIKMIN4_OPTION_GROUPS, Pikmin4Options, dandori_values
from .check_policy import automatic_checks


class Pikmin4Item(Item):
    game = "Pikmin 4"


class Pikmin4Location(Location):
    game = "Pikmin 4"


class Pikmin4Patch(APPatch):
    game = "Pikmin 4"
    patch_file_ending = ".appikmin4"

    def __init__(self, payload: dict, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.payload = payload

    def write_contents(self, opened_zipfile: zipfile.ZipFile) -> None:
        super().write_contents(opened_zipfile)
        opened_zipfile.writestr("patch.json", json.dumps(self.payload, ensure_ascii=False, indent=2))


class Pikmin4Web(WebWorld):
    theme = "grassFlowers"
    option_groups = PIKMIN4_OPTION_GROUPS


class Pikmin4World(World):
    """Experimental overworld treasure checks with provisional area passes."""

    game = "Pikmin 4"
    web = Pikmin4Web()
    item_name_to_id = ITEM_IDS
    location_name_to_id = LOCATION_IDS
    topology_present = True
    item_name_groups = {
        "Area Passes": set(PASS_NAMES) | {PROGRESSIVE_AREA},
        "Cave Keys": ({cave_key(group) for group in CAVES}
                      | {dandori_cave_key(group) for group in DANDORI_SP_CAVES}
                      | {dandori_cave_key(group) for group in DANDORI_VS_CAVES}
                      | {CAVE_ACCESS, DANDORI_CHALLENGES_KEY, DANDORI_BATTLES_KEY}),
        "Story Unlocks": set(STORY_ITEMS),
        "Treasure Tokens": {TREASURE_TOKEN},
    }
    options_dataclass = Pikmin4Options

    def generate_early(self) -> None:
        manifest = json.loads(get_data(__package__, "archipelago.json").decode("utf-8"))
        expected_ver = str(manifest.get("world_version", "")).strip()
        yaml_ver = str(self.options.world_version.value or "").strip()
        if yaml_ver and expected_ver and yaml_ver != expected_ver:
            raise ValueError(
                f"Incompatible Pikmin 4 YAML/APWorld version: YAML specifies {yaml_ver!r}, "
                f"but installed pikmin4.apworld is {expected_ver!r}. "
                "Update pikmin4.apworld or re-export your YAML from the matching launcher."
            )
        if self.options.auto_checks.value:
            self.options.dandori_preset.value = 1
            for name, enabled in automatic_checks(dandori_values(self.options)).items():
                getattr(self.options, name).value = int(enabled)
        if not self.options.story_components.value:
            for name in ("onion_logic", "flarlic_logic", "rescue_logic", "oatchi_logic",
                         "include_night", "surface_treasures"):
                getattr(self.options, name).value = self.options.story_logic.value
        # Keep randomize_onions synced with legacy onion_logic / randomize_red_onion flags.
        if self.options.randomize_onions.value == 1 or self.options.randomize_red_onion.value:
            self.options.randomize_onions.value = 1
            self.options.onion_logic.value = 1
            self.options.randomize_red_onion.value = 1
        elif self.options.randomize_onions.value == 2 or not self.options.onion_logic.value:
            self.options.randomize_onions.value = 2
            self.options.onion_logic.value = 0
            self.options.randomize_red_onion.value = 0
        else:
            self.options.randomize_onions.value = 0
            self.options.onion_logic.value = 1
            self.options.randomize_red_onion.value = 0
        if self.options.goal.value == 2:
            self.options.flarlic_logic.value = 1
        if self.options.include_night.value:
            self.options.rescue_logic.value = 1
        # Prevent Sphere 1 from shrinking to just Title Screen (guaranteed FillError).
        has_sst_source = any((
            self.options.surface_treasures.value,
            self.options.creaturesanity.value,
            self.options.encounter_checks.value,
            self.options.breakable_checks.value,
            self.options.discovery_checks.value,
            bool(self.options.sparklium_checks.value),
        ))
        if not has_sst_source:
            self.options.surface_treasures.value = 1
        families = (
            ("pass_placement", set(self.area_items())),
            ("key_placement", {name for name in self.active_passes()
                               if name == CAVE_ACCESS or name in self.item_name_groups["Cave Keys"]}),
            ("story_placement", set(self.active_passes()) & set(STORY_ITEMS)),
            ("token_placement", {TREASURE_TOKEN} if self.options.goal.value == 0 else set()),
        )
        for option, names in families:
            mode = getattr(self.options, option).value
            if mode == 0:
                mode = 2 if self.options.randomizer.value == 1 and option != "token_placement" else 1
            if mode == 3 and names and self.multiworld.players == 1:
                raise ValueError(f"{option}: 'other' requires at least two players. Use 'local' or 'anywhere'.")
            if mode == 2:
                conflict = names & self.options.non_local_items.value
                if conflict:
                    raise ValueError(f"Items set both local and non-local: {sorted(conflict)}")
                self.options.local_items.value.update(names)
            elif mode == 3:
                conflict = names & self.options.local_items.value
                if conflict:
                    raise ValueError(f"Items set both local and non-local: {sorted(conflict)}")
                self.options.non_local_items.value.update(names)

    def goal_token_count(self) -> int:
        if self.options.goal.value != 0:
            return 0
        available = self.location_count() - len(self.active_world_checks()) - len(self.active_passes())
        return max(1, ceil(available * self.options.treasure_goal_percentage.value / 100))

    def goal_area_count(self) -> int:
        passes = self.area_items()
        if not passes:
            return 0
        return max(1, min(len(passes), ceil(len(passes) * self.options.area_goal_percentage.value / 100)))

    def area_order_indices(self) -> list[int]:
        if hasattr(self, "_area_order_indices"):
            return self._area_order_indices
        active_n = len(self.active_areas())
        order = list(range(len(AREAS)))
        mode = self.options.area_order.value
        if mode == 1 and active_n > 2:
            tail = order[1:active_n]
            self.random.shuffle(tail)
            order[1:active_n] = tail
        elif mode == 2 and active_n > 1:
            head = order[:active_n]
            self.random.shuffle(head)
            order[:active_n] = head
        self._area_order_indices = order
        return order

    def active_areas(self):
        return AREAS[:(2, 3, len(AREAS))[self.options.area_scope.value]]

    def story_enabled(self):
        return any(getattr(self.options, key).value for key in
                   ("onion_logic", "flarlic_logic", "rescue_logic", "oatchi_logic",
                    "include_night", "surface_treasures"))

    def active_passes(self):
        passes = self.area_items()
        if self.options.onion_logic.value:
            passes += tuple(name for name in STORY_ITEMS if name.endswith(" Onion") and name != "Red Onion")
            if self.options.randomize_red_onion.value:
                passes += ("Red Onion",)
        if self.options.flarlic_logic.value:
            passes += ("Flarlic",) * 8
        if self.options.rescue_logic.value:
            passes += ("Russ Rescued", "Dingo Rescued", "Yonny Rescued", "Leafling Rescued")
        if self.options.include_night.value:
            passes += ("Glow Pikmin",)
        if self.options.oatchi_logic.value:
            passes += ("Progressive Oatchi",) * 3
        if not self.options.include_caves.value:
            return passes
        dandori_keys = ()
        dmode = self.options.dandori_cave_keys.value
        if dmode == 1:
            dandori_keys = (DANDORI_CHALLENGES_KEY, DANDORI_BATTLES_KEY)
        elif dmode == 2:
            active_area_names = {area.name for area in self.active_areas()}
            dandori_keys = tuple(
                dandori_cave_key(group)
                for group, area_name in sorted({**DANDORI_SP_CAVES, **DANDORI_VS_CAVES}.items())
                if area_name in active_area_names
            )
        if self.options.individual_cave_keys.value:
            groups = sorted({t["group"] for t in self.active_treasures() if t.get("kind") == "cave"})
            groups = sorted(set(groups) | {m["group"] for m in
                            self.active_exploration() + self.active_world_checks()
                            if m["group"].startswith("Cave")})
            return passes + tuple(cave_key(group) for group in groups) + dandori_keys
        return passes + (CAVE_ACCESS,) + dandori_keys

    def area_items(self):
        passes = tuple(area.pass_name for area in self.active_areas() if area.pass_name)
        if self.options.area_unlocks.value == 1:
            return (PROGRESSIVE_AREA,) * len(passes)
        return passes

    def active_treasures(self):
        areas = {area.name for area in self.active_areas()}
        selected = [t for t in TREASURES if t["area"] in areas]
        if self.options.surface_treasures.value:
            selected.extend(t for t in STORY_EXTRA if t["area"] in areas)
        for t in CANDIDATES:
            kind = t["kind"]
            if kind == "cave" and (self.options.individual_cave_keys.value or self.story_enabled()):
                parent = CAVE_PARENT.get(t["group"])
                if (parent and parent not in areas) or (not parent and len(areas) < len(AREAS)):
                    continue
            if ((kind == "olimar" and self.options.include_olimar.value and t["area"] in areas)
                or (kind == "cave" and self.options.include_caves.value)
                or (kind == "command_post" and self.options.include_command_post.value)):
                selected.append(t)
        return selected

    def active_story_markers(self):
        areas = {area.name for area in self.active_areas()}
        result = []
        onion_kinds = {"yellow", "blue", "ice", "rock", "wing", "white", "purple"}
        for marker in STORY_MARKERS + SST_STORY:
            kind = marker["kind"]
            if not ((kind in onion_kinds and self.options.onion_logic.value)
                    or (kind == "flarlic" and self.options.flarlic_logic.value)
                    or (kind in ("castaway", "leafling") and self.options.rescue_logic.value)):
                continue
            if marker["area"] in areas:
                result.append(marker)
            elif marker["group"].startswith("Cave") and self.options.include_caves.value:
                parent = CAVE_PARENT.get(marker["group"])
                if parent in areas or (parent is None and len(areas) == len(AREAS)):
                    result.append(marker)
        return tuple(result)

    def active_exploration(self):
        areas = {area.name for area in self.active_areas()}
        result = []
        for marker in EXPLORATION:
            if marker["kind"] == "wild":
                if not self.options.wild_pikmin_checks.value:
                    continue
                group = marker["group"]
                if group.startswith("Cave"):
                    if (self.options.include_caves.value and group in CAVES
                            and CAVE_PARENT.get(group) in areas):
                        result.append(marker)
                elif self.options.include_olimar.value and marker["area"] in areas:
                    result.append(marker)
            elif self.options.exploration_checks.value and marker["area"] in areas:
                result.append(marker)
        return tuple(result)

    def active_world_checks(self):
        enabled = {"encounters": bool(self.options.encounter_checks.value or self.options.creaturesanity.value),
                   "breakables": self.options.breakable_checks.value,
                   "mechanisms": self.options.mechanism_checks.value,
                   "discoveries": self.options.discovery_checks.value}
        if not any(enabled.values()):
            return ()
        areas = {area.name for area in self.active_areas()}
        selected = []
        for marker in WORLD_CHECKS:
            if not enabled[marker["category"]]:
                continue
            mode, group = marker["mode"], marker["group"]
            if mode == "cave":
                parent = CAVE_PARENT.get(group)
                if not self.options.include_caves.value or group not in CAVES:
                    continue
                if (parent and parent not in areas) or (not parent and len(areas) < len(AREAS)):
                    continue
            elif mode == "command_post":
                if not self.options.include_command_post.value:
                    continue
            else:
                if marker["area"] not in areas:
                    continue
                if mode == "night" and not self.options.include_night.value:
                    continue
                if mode == "olimar" and not self.options.include_olimar.value:
                    continue
            selected.append(marker)
        return tuple(selected)

    def active_sparklium_milestones(self):
        mode = self.options.sparklium_checks.value
        if mode == 0:
            return ()
        max_spark = (4000, 7000, 13000)[self.options.area_scope.value]
        if mode == 1:
            pool = SPARKLIUM_MILESTONES
        elif mode == 2:
            pool = tuple(m for m in SPARKLIUM_MILESTONES if m % 500 == 0)
        elif mode == 3:
            pool = tuple(m for m in SPARKLIUM_MILESTONES if m % 1000 == 0)
        else:
            pool = SPARKLIUM_AREA_THRESHOLDS
        return tuple(m for m in pool if m <= max_spark)

    def location_count(self):
        return (1 + len(self.active_treasures()) + len(self.active_story_markers())
                + len(self.active_exploration()) + len(self.active_world_checks())
                + len(self.active_sparklium_milestones())
                + (len(NIGHT_CHECKS) if self.options.include_night.value else 0))

    def create_item(self, name: str) -> Pikmin4Item:
        if name in FILLER_ITEM_NAMES:
            classification = ItemClassification.filler
        elif name in TREASURE_ITEM_NAMES:
            classification = ItemClassification.useful
        else:
            classification = ItemClassification.progression
        return Pikmin4Item(name, classification, ITEM_IDS[name], self.player)

    def get_filler_item_name(self) -> str:
        return self.random.choices(FILLER_ITEMS, weights=FILLER_ITEM_WEIGHTS, k=1)[0]

    def create_regions(self) -> None:
        menu = Region("Menu", self.player, self.multiworld)
        self.multiworld.regions.append(menu)
        menu.locations.append(Pikmin4Location(self.player, TITLE_LOCATION, LOCATION_IDS[TITLE_LOCATION], menu))
        regions = {}
        active = self.active_areas()
        order = self.area_order_indices()
        slot_of_area = {order[slot]: slot for slot in range(len(active))}
        for area_idx, area in enumerate(active):
            region = Region(area.name, self.player, self.multiworld)
            regions[area.name] = region
            self.multiworld.regions.append(region)
            entrance = menu.connect(region, f"Travel to {area.name}")
            slot = slot_of_area.get(area_idx, area_idx)
            if slot > 0:
                if self.options.area_unlocks.value == 1:
                    entrance.access_rule = lambda state, count=slot: state.has(PROGRESSIVE_AREA, self.player, count)
                else:
                    pass_name = PASS_NAMES[slot - 1]
                    entrance.access_rule = lambda state, name=pass_name: state.has(name, self.player)

        def cave_region(group):
            region_name = f'{CAVES.get(group, group)} ({group})'
            if region_name not in regions:
                region = Region(region_name, self.player, self.multiworld)
                regions[region_name] = region
                self.multiworld.regions.append(region)
                key = cave_key(group) if self.options.individual_cave_keys.value else CAVE_ACCESS
                parent = CAVE_PARENT.get(group)
                source = regions.get(parent, menu) if (
                    self.options.individual_cave_keys.value or self.story_enabled()) else menu
                entrance = source.connect(region, f"Travel to {region_name}")
                req_entry_items: list[str] = [key]
                # Verified Pikmin 4 cave entrance requirements (Pikipedia):
                # - Cave004 (Aquiferous Summit), Cave005 (Industrial Maze), Cave033 (Hectic Hollows):
                #   high ledges requiring Oatchi Jump (unlocked the day after Russ is rescued).
                # - Cave014 (Engulfed Castle): submerged undrainable water (Blue Pikmin only; F5 has Purple Candypops).
                # - Cave022 (Frozen Inferno): burning stovetop (Red Pikmin + Scorch Guard from Russ's Lab).
                if self.options.rescue_logic.value and group in ("Cave004", "Cave005", "Cave033"):
                    req_entry_items.append("Russ Rescued")
                if self.options.onion_logic.value and group == "Cave014":
                    req_entry_items.append("Blue Onion")
                if group == "Cave022":
                    if self.options.onion_logic.value and self.options.randomize_red_onion.value:
                        req_entry_items.append("Red Onion")
                    if self.options.rescue_logic.value:
                        req_entry_items.append("Russ Rescued")
                if group in DANDORI_SP_BY_CAVE and self.options.include_caves.value:
                    dmode = self.options.dandori_cave_keys.value
                    if dmode == 1:
                        req_entry_items.append(DANDORI_CHALLENGES_KEY)
                    elif dmode == 2:
                        req_entry_items.append(dandori_cave_key(DANDORI_SP_BY_CAVE[group]))
                req_tuple = tuple(dict.fromkeys(req_entry_items))
                if group == "Cave032" and self.options.onion_logic.value:
                    # Oasis of Order (CaveSP012) sits behind the 3 GHibaPoison spouts in Area006.
                    white_opts = ("White Onion",) + tuple(
                        cave_key(c) if self.options.individual_cave_keys.value else CAVE_ACCESS
                        for c in ("Cave012", "Cave019", "Cave021")
                        if CAVE_PARENT.get(c) in {a.name for a in active}
                    )
                    white_opts = tuple(dict.fromkeys(white_opts))
                    entrance.access_rule = lambda state, reqs=req_tuple, wo=white_opts: (
                        state.has_all(reqs, self.player) and any(state.has(it, self.player) for it in wo)
                    )
                else:
                    entrance.access_rule = lambda state, reqs=req_tuple: state.has_all(reqs, self.player)
            return regions[region_name]

        for amount in self.active_sparklium_milestones():
            loc = Pikmin4Location(self.player, sparklium_location_name(amount), sparklium_location_id(amount), menu)
            # Gate higher Sparklium milestones behind area access so AP never puts unreachable totals in Sphere 1.
            # Sphere-1 SST surface treasures total ~450 Sparklium, so >500 requires Area 2+.
            needed_slot = (0 if amount <= 500 else 1 if amount <= 1500 else 2 if amount <= 4000
                           else 3 if amount <= 7000 else 4 if amount <= 11000 else 5)
            needed_slot = min(needed_slot, max(0, len(active) - 1))
            if needed_slot > 0:
                if self.options.area_unlocks.value == 1:
                    loc.access_rule = lambda state, count=needed_slot: state.has(PROGRESSIVE_AREA, self.player, count)
                else:
                    pass_name = PASS_NAMES[needed_slot - 1]
                    loc.access_rule = lambda state, name=pass_name: state.has(name, self.player)
            menu.locations.append(loc)
        heavy_weights = {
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
        # Verified surface subregion barriers across all 6 main areas (RomFS + radar maps + Pikipedia).
        # Every rule respects active options (onion_logic, include_caves, rescue_logic, area_scope)
        # and avoids self-cycles on Onion pickup locations.
        def _compose_rule(prev, extra):
            if prev is None:
                return extra
            return lambda state, a=prev, b=extra: a(state) and b(state)

        active_area_names = {a.name for a in active}
        has_onion_opt = bool(self.options.onion_logic.value)
        has_caves_opt = bool(self.options.include_caves.value)

        def _any_of_rule(onions: tuple[str, ...] = (), caves: tuple[str, ...] = ()):
            if onions and not has_onion_opt:
                return None
            opts: list[str] = []
            if has_onion_opt:
                opts.extend(onions)
            if has_caves_opt:
                for cid in caves:
                    if CAVE_PARENT.get(cid) in active_area_names:
                        opts.append(cave_key(cid) if self.options.individual_cave_keys.value else CAVE_ACCESS)
            uniq = tuple(dict.fromkeys(opts))
            if not uniq:
                return None
            return lambda state, items=uniq: any(state.has(it, self.player) for it in items)

        c004_key = cave_key("Cave004") if self.options.individual_cave_keys.value else CAVE_ACCESS
        sst_yellow_ok = _any_of_rule(("Yellow Onion",), ("Cave002",))
        sst_ice_blue_ok = _any_of_rule(("Ice Onion", "Blue Onion"), ("Cave001",))
        sst_c004_reqs = tuple(dict.fromkeys(
            ([c004_key] if has_caves_opt else [])
            + (["Russ Rescued"] if self.options.rescue_logic.value else [])
        ))

        # Area002 (Blossoming Arcadia)
        arc_yellow_ok = _any_of_rule(("Yellow Onion",), ("Cave007", "Cave002"))
        arc_yellow_onion_spot_ok = _any_of_rule((), ("Cave007", "Cave002"))
        arc_ice_ok = _any_of_rule(("Ice Onion",), ("Cave006", "Cave001"))

        # Area003 (Serene Shores)
        ss_blue_onion_spot_ok = _any_of_rule(("Ice Onion",), ("Cave001", "Cave006"))

        # Area010 (Hero's Hideaway)
        hh_ice_onion_spot_ok = _any_of_rule((), ("Cave001", "Cave004", "Cave006", "Cave022"))

        # Area004 (Giant's Hearth)
        gh_water_ok = _any_of_rule(("Blue Onion", "Ice Onion"), ("Cave001", "Cave006"))

        # Area006 (Primordial Thicket)
        pt_white_ok = _any_of_rule(("White Onion",), ("Cave012", "Cave019", "Cave021"))
        pt_swamp_ok = _any_of_rule(("Wing Onion", "Ice Onion"), ("Cave001", "Cave006"))

        def _surface_coord_rule(area_name: str, px: float, py: float, mtype: str = ""):
            if area_name == "Sun-Speckled Terrace":
                if px <= -3200.0 and py <= -1000.0 and sst_c004_reqs:
                    return lambda state, reqs=sst_c004_reqs: state.has_all(reqs, self.player)
                if px <= -2100.0:
                    return sst_yellow_ok
                # South pond (WaterBox00: center -295,2580, size 1800x1200) submerged encounters.
                if -1195.0 <= px <= 605.0 and 1980.0 <= py <= 3180.0 and mtype != "water-water":
                    return sst_ice_blue_ok
                # Eyebrow pot loop (GCrackPot cluster at 796..901, -1394..-1499) requires Oatchi Rush.
                if 400.0 <= px <= 1150.0 and -1550.0 <= py <= -950.0 and self.options.oatchi_logic.value:
                    return lambda state: (
                        state.has("Oatchi Rush", self.player)
                        or state.has("Progressive Oatchi", self.player, 2)
                    )
            elif area_name == "Blossoming Arcadia":
                if px >= 1200.0 and py <= -1300.0:
                    return arc_yellow_ok
                if px <= -2200.0 and py >= 800.0:
                    return arc_yellow_ok
                if -900.0 <= px <= 2100.0 and py >= 1700.0:
                    return arc_ice_ok
                # Submerged encounters in Blossoming Arcadia central pond (WaterBox00).
                if mtype == "creature" and -1450.0 <= px <= -900.0 and -760.0 <= py <= 380.0:
                    return _any_of_rule(("Blue Onion", "Ice Onion"), ("Cave001", "Cave006"))
            elif area_name == "Primordial Thicket":
                if px <= -2800.0 and 900.0 <= py <= 1800.0:
                    return pt_white_ok
            return None

        for treasure in self.active_treasures():
            kind = treasure.get("kind", "overworld")
            if kind == "cave":
                region = cave_region(treasure["group"])
            elif kind == "command_post":
                region = menu
            else:
                region = regions[treasure["area"]]
            name = treasure_location_name(treasure)
            location = Pikmin4Location(self.player, name, treasure["id"], region)
            t_reqs: list[str] = []
            t_oatchi = 0
            t_flarlic = 0
            t_carry_weight = 0
            if self.options.oatchi_logic.value and treasure["area"] == "Sun-Speckled Terrace" and treasure["name"] == "Temporal Mechanism":
                t_oatchi = 2
            if self.options.onion_logic.value and treasure["name"] == "Unfloatable Boat" and kind == "overworld":
                t_reqs.append("Blue Onion")
            if kind != "cave" and treasure["area"] == "Sun-Speckled Terrace" and treasure["name"] in ("Fire-Breathing Feast", "Talisman of Life (Moon)"):
                t_reqs.extend(sst_c004_reqs)
            if kind != "cave" and treasure["area"] == "Sun-Speckled Terrace" and self.options.onion_logic.value and self.options.randomize_red_onion.value:
                if treasure["name"] == "Double Dragon-Eyed Scope":
                    # Weight 12 exceeds starting 5 Red Pikmin + Oatchi size 1 (max 8).
                    t_reqs.append("Red Onion")
                elif treasure["name"] == "Child of the Earth":
                    # Weight 7 exceeds starting 5 Red Pikmin (needs Red Onion or Oatchi Adult).
                    if not self.options.oatchi_logic.value:
                        t_reqs.append("Red Onion")
            w = heavy_weights.get(treasure["name"], 0)
            if w >= 1000:
                if self.options.onion_logic.value:
                    t_reqs.append("Purple Onion")
                if self.options.flarlic_logic.value:
                    t_flarlic = max(t_flarlic, 8)
            elif w > 20 and self.options.flarlic_logic.value:
                t_carry_weight = w
            base_rule = None
            if t_reqs or t_oatchi or t_flarlic or t_carry_weight:
                reqs_t = tuple(dict.fromkeys(t_reqs))
                fl_min = t_flarlic
                oa_min = t_oatchi
                cw = t_carry_weight
                need_fl = min(8, (cw - 20 + 9) // 10) if cw else 0
                has_oatchi_opt = bool(self.options.oatchi_logic.value)
                base_rule = (
                    lambda state, reqs=reqs_t, fl=fl_min, oa=oa_min, nfl=need_fl, oo=has_onion_opt, oao=has_oatchi_opt: (
                        (not reqs or state.has_all(reqs, self.player))
                        and (not fl or state.has("Flarlic", self.player, fl))
                        and (not oa or state.has("Oatchi Rush", self.player) or state.has("Progressive Oatchi", self.player, oa))
                        and (not nfl or state.has("Flarlic", self.player, nfl)
                             or (oo and state.has("Purple Onion", self.player))
                             or (oao and state.has("Progressive Oatchi", self.player, 1)))
                    )
                )
            if kind != "cave":
                tname = treasure["name"]
                tarea = treasure["area"]
                if tarea == "Sun-Speckled Terrace":
                    if tname in ("Satellite Shield", "Snack Bean", "Mysterious Carriage") and sst_yellow_ok is not None:
                        base_rule = _compose_rule(base_rule, sst_yellow_ok)
                    elif tname == "Orb of Destruction" and sst_ice_blue_ok is not None:
                        base_rule = _compose_rule(base_rule, sst_ice_blue_ok)
                elif tarea == "Blossoming Arcadia":
                    if tname in ("Floral Instigator", "Wind Detector", "Octoplus", "Mooching Vase") and arc_yellow_ok is not None:
                        base_rule = _compose_rule(base_rule, arc_yellow_ok)
                    elif tname in ("Velvety Dreamdrop", "Wayward Moon", "Sphere of Fuzzy Feelings") and arc_ice_ok is not None:
                        base_rule = _compose_rule(base_rule, arc_ice_ok)
                if tarea == "Sun-Speckled Terrace" and tname == "Child of the Earth" and self.options.onion_logic.value and self.options.randomize_red_onion.value and self.options.oatchi_logic.value:
                    base_rule = _compose_rule(base_rule, lambda state: state.has("Red Onion", self.player) or state.has("Progressive Oatchi", self.player, 1))
                elif tarea == "Giant's Hearth":
                    if tname == "Birdy Bed" and gh_water_ok is not None:
                        base_rule = _compose_rule(base_rule, gh_water_ok)
                elif tarea == "Primordial Thicket":
                    if tname == "Mock Bottom" and pt_white_ok is not None:
                        base_rule = _compose_rule(base_rule, pt_white_ok)
                    elif tname in ("Beckoning Mannequin", "Bathing Pool") and pt_swamp_ok is not None:
                        base_rule = _compose_rule(base_rule, pt_swamp_ok)
            if base_rule is not None:
                location.access_rule = base_rule
            region.locations.append(location)

        # SST_STORY entries 0x504BA103..0x504BA10A live inside Sun-Speckled Terrace caves
        # (Cave001/002/004/005/033, CaveSP001, CaveVS000) rather than on the open surface.
        sst_cave_map = {
            0x504BA103: "Cave001",
            0x504BA104: "Cave001",
            0x504BA105: "Cave002",
            0x504BA106: "Cave004",
            0x504BA107: "Cave005",
            0x504BA108: "Cave033",
        }
        dandori_mode = self.options.dandori_cave_keys.value
        for marker in self.active_story_markers():
            mid = marker["id"]
            if marker["group"].startswith("Cave"):
                region = cave_region(marker["group"])
            elif mid in sst_cave_map and self.options.include_caves.value:
                region = cave_region(sst_cave_map[mid])
            else:
                region = regions[marker["area"]]
            name = story_location_name(marker)
            loc = Pikmin4Location(self.player, name, mid, region)
            s_rule = None
            if mid == 0x504BA100:
                s_rule = _any_of_rule((), ("Cave002",))
            elif mid == 0x504BA101:
                s_rule = _any_of_rule(("Ice Onion",), ("Cave001",))
            elif mid == 0x504B9004:
                # Area002 Yellow Onion: anti-cycle (never require Yellow Onion itself).
                s_rule = arc_yellow_onion_spot_ok
            elif mid == 0x504B9008:
                # Area003 Blue Onion: anti-cycle (never require Blue Onion itself).
                s_rule = ss_blue_onion_spot_ok
            elif mid == 0x504B9018:
                # Area010 Ice Onion inside Hydro Jelly: anti-cycle (never require Ice Onion itself).
                s_rule = hh_ice_onion_spot_ok
            elif mid == 0x504B9014:
                # Area006 Wing Onion behind 3 poison spouts: anti-cycle (never require Wing Onion itself).
                s_rule = pt_white_ok
            elif mid == 0x504B9011:
                # Area006 Leafling behind 3 poison spouts.
                s_rule = pt_white_ok
            elif mid == 0x504BA108 and self.options.oatchi_logic.value:
                s_rule = lambda state: (
                    state.has("Oatchi Rush", self.player)
                    or state.has("Progressive Oatchi", self.player, 2)
                )
            elif mid == 0x504BA109:
                if self.options.include_caves.value:
                    if dandori_mode == 1:
                        s_rule = lambda state: state.has(DANDORI_CHALLENGES_KEY, self.player)
                    elif dandori_mode == 2:
                        sp_key = dandori_cave_key("CaveSP001")
                        s_rule = lambda state, k=sp_key: state.has(k, self.player)
                    elif not self.options.individual_cave_keys.value:
                        s_rule = lambda state: state.has(CAVE_ACCESS, self.player)
            elif mid == 0x504BA10A:
                if self.options.include_caves.value:
                    if dandori_mode == 1:
                        s_rule = lambda state: state.has(DANDORI_BATTLES_KEY, self.player)
                    elif dandori_mode == 2:
                        vs_key = dandori_cave_key("CaveVS000")
                        s_rule = lambda state, k=vs_key: state.has(k, self.player)
                    elif not self.options.individual_cave_keys.value:
                        s_rule = lambda state: state.has(CAVE_ACCESS, self.player)
            if s_rule is not None:
                loc.access_rule = s_rule
            region.locations.append(loc)
        for marker in self.active_exploration():
            region = cave_region(marker["group"]) if marker["group"].startswith("Cave") else regions[marker["area"]]
            region.locations.append(Pikmin4Location(self.player, exploration_location_name(marker), marker["id"], region))
        night_reqs = ("Russ Rescued", "Dingo Rescued", "Yonny Rescued", "Leafling Rescued", "Glow Pikmin")
        area_tiers = {
            "Sun-Speckled Terrace": 1,
            "Blossoming Arcadia": 2,
            "Serene Shores": 3,
            "Hero's Hideaway": 4,
            "Giant's Hearth": 5,
            "Primordial Thicket": 6,
        }
        for marker in self.active_world_checks():
            mode = marker["mode"]
            if mode == "cave":
                region = cave_region(marker["group"])
            elif mode == "command_post":
                region = menu
            else:
                region = regions[marker["area"]]
            location = Pikmin4Location(self.player, world_check_name(marker), marker["id"], region)
            req_items: set[str] = set()
            req_flarlic = 0
            req_oatchi = 0
            if mode == "night":
                req_items.update(night_reqs)
            if marker["category"] == "encounters":
                # Conservative combat logic (stronger when Dandori randomizes enemies into elemental/armored/boss slots).
                eff_area = marker["area"] or CAVE_PARENT.get(marker["group"])
                tier = area_tiers.get(eff_area, 2)
                rand_creatures = bool(
                    self.options.dandori_preset.value
                    and self.options.dandori_rand_creatures.value
                )
                boss_pool = rand_creatures and (
                    bool(self.options.dandori_all_bosses.value)
                    or not bool(self.options.dandori_retain_non_bosses.value)
                )
                if self.options.oatchi_logic.value:
                    if boss_pool or tier >= 3 or (tier >= 2 and mode == "cave"):
                        req_oatchi = 2
                    elif rand_creatures:
                        req_oatchi = 2 if mode in ("cave", "night") or tier >= 2 else 1
                if self.options.flarlic_logic.value:
                    if boss_pool:
                        req_flarlic = min(6, max(3, tier))
                    elif rand_creatures:
                        req_flarlic = 1 if (tier == 1 and mode == "day") else min(6, max(2, tier - 1 + (1 if mode in ("cave", "night") else 0)))
                    elif tier >= 2 or mode in ("cave", "night"):
                        req_flarlic = min(6, max(1, tier - 1) + (1 if mode in ("cave", "night") else 0))
                if self.options.onion_logic.value:
                    if self.options.randomize_red_onion.value:
                        req_items.add("Red Onion")
                    if boss_pool:
                        req_items.update(("Yellow Onion", "Blue Onion", "Ice Onion", "Rock Onion"))
                    elif rand_creatures:
                        req_items.update(("Yellow Onion", "Ice Onion", "Rock Onion"))
                        if tier >= 2 or mode == "cave":
                            req_items.add("Blue Onion")
                    else:
                        if tier >= 3:
                            req_items.update(("Yellow Onion", "Blue Onion"))
                        if tier >= 5:
                            req_items.update(("Ice Onion", "Rock Onion"))
            gates_preserved = (not self.options.dandori_preset.value
                               or not self.options.dandori_rand_objects.value
                               or self.options.dandori_exclude_gates.value)
            # Verified from worlds/pikmin4/world_checks.json (candypop-* markers per cave).
            cave_candypops = {
                "Cave002": ("red",), "Cave004": ("ice", "red"), "Cave006": ("ice",),
                "Cave007": ("yellow",), "Cave010": ("red", "rock"), "Cave011": ("blue",),
                "Cave012": ("ice", "white"), "Cave013": ("red", "wing", "yellow"),
                "Cave014": ("purple",), "Cave016": ("blue", "ice", "purple", "red", "white", "yellow"),
                "Cave017": ("white",), "Cave018": ("wing",), "Cave019": ("purple", "white"),
                "Cave021": ("white",), "Cave022": ("ice", "red"), "Cave023": ("purple",),
                "Cave024": ("white", "wing"), "Cave025": ("purple", "wing"), "Cave026": ("purple",),
                "Cave027": ("wing",), "Cave031": ("purple",), "Cave032": ("purple",),
                "Cave034": ("ice",), "Cave035": ("purple",),
            }
            if self.options.oatchi_logic.value and marker["type"] == "breakable-pot":
                req_oatchi = max(req_oatchi, 2)
            req_any_of: tuple[str, ...] = ()
            if self.options.onion_logic.value and gates_preserved:
                cp = cave_candypops.get(marker["group"], ()) if mode == "cave" else ()
                mtype = marker["type"]
                if mtype == "gate-electric" and "yellow" not in cp:
                    req_items.add("Yellow Onion")
                elif mtype in ("gate-ice", "breakable-hydrojelly") and "ice" not in cp:
                    req_items.add("Ice Onion")
                elif mtype in ("gate-crystal", "breakable-crystal") and "rock" not in cp:
                    req_items.add("Rock Onion")
                elif mtype in ("hazardspout-poison", "breakable-spotcappoison", "breakable-kingcappoison") and "white" not in cp:
                    req_items.add("White Onion")
                elif mtype == "water-swamp" and "ice" not in cp and "wing" not in cp:
                    req_any_of = ("Ice Onion", "Wing Onion")
            if req_items or req_flarlic or req_oatchi or req_any_of:
                reqs_tuple = tuple(sorted(req_items))
                rule = (
                    lambda state, reqs=reqs_tuple, fl=req_flarlic, oa=req_oatchi, any_of=req_any_of: (
                        (not reqs or state.has_all(reqs, self.player))
                        and (not fl or state.has("Flarlic", self.player, fl))
                        and (not oa or state.has("Progressive Oatchi", self.player, oa))
                        and (not any_of or any(state.has(it, self.player) for it in any_of))
                    )
                )
            else:
                rule = None
            if mode == "day":
                pos = marker.get("position") or {}
                px, py = float(pos.get("x", 0.0)), float(pos.get("y", 0.0))
                area_sub_rule = _surface_coord_rule(marker.get("area", ""), px, py, marker.get("type", ""))
                if area_sub_rule is not None:
                    rule = _compose_rule(rule, area_sub_rule)
                if marker["id"] == 0x50500303 and gh_water_ok is not None:
                    rule = _compose_rule(rule, gh_water_ok)
            if rule is not None:
                location.access_rule = rule
            region.locations.append(location)
        if self.options.include_night.value:
            night_reqs = ("Russ Rescued", "Dingo Rescued", "Yonny Rescued", "Leafling Rescued", "Glow Pikmin")
            for name in NIGHT_CHECKS:
                location = Pikmin4Location(self.player, f"Night Expedition - {name}", LOCATION_IDS[f"Night Expedition - {name}"], menu)
                location.access_rule = lambda state, reqs=night_reqs: state.has_all(reqs, self.player)
                menu.locations.append(location)

        goal = Pikmin4Location(self.player, GOAL_LOCATION, None, menu)
        passes = self.area_items()
        if self.options.goal.value == 0:
            required = self.goal_token_count()
            goal.access_rule = lambda state: state.has(TREASURE_TOKEN, self.player, required)
        elif self.options.goal.value == 2:
            goal.access_rule = lambda state: state.has("Flarlic", self.player, 8)
        elif self.options.goal.value in (3, 4):
            # Olimar's rescue & Shipwreck Tale are in-game story events tied to Hero's Hideaway.
            if self.options.area_unlocks.value == 1:
                req = min(3, len(passes))
                goal.access_rule = lambda state, r=req: state.has(PROGRESSIVE_AREA, self.player, r)
            elif "Hero's Hideaway Pass" in passes:
                goal.access_rule = lambda state: state.has("Hero's Hideaway Pass", self.player)
            else:
                goal.access_rule = lambda state: state.has_all(passes, self.player)
        elif self.options.goal.value == 5:
            # True ending: defeat Louie & Ancient Sirehound in Cavern for a King (Primordial Thicket).
            if self.options.area_unlocks.value == 1:
                goal.access_rule = lambda state: state.has(PROGRESSIVE_AREA, self.player, len(passes))
            else:
                goal.access_rule = lambda state: state.has_all(passes, self.player)
        else:
            req = self.goal_area_count()
            if self.options.area_unlocks.value == 1:
                goal.access_rule = lambda state, r=req: state.has(PROGRESSIVE_AREA, self.player, r)
            else:
                goal.access_rule = lambda state, ps=passes, r=req: (
                    sum(1 for p in ps if state.has(p, self.player)) >= r
                )
        goal.place_locked_item(Pikmin4Item(VICTORY, ItemClassification.progression, None, self.player))
        menu.locations.append(goal)

    def create_items(self) -> None:
        items = [self.create_item(name) for name in self.active_passes()]
        items.extend(self.create_item(TREASURE_TOKEN) for _ in range(self.goal_token_count()))
        location_count = self.location_count()
        # Add real named treasure items for the active areas (strictly respecting area_scope,
        # include_caves, and include_command_post) before filling remaining slots with concrete
        # Raw Material / consumable item packs.
        remaining = max(0, location_count - len(items))
        for treasure in self.active_treasures():
            if remaining <= 0:
                break
            code = str(treasure.get("treasure_id", "")).upper()
            if not code and treasure.get("name"):
                code = REAL_CODE_BY_NAME.get(str(treasure["name"]).strip().casefold(), "")
            item_name = TREASURE_ITEM_BY_CODE.get(code)
            if item_name:
                items.append(self.create_item(item_name))
                remaining -= 1
        items.extend(self.create_item(self.get_filler_item_name()) for _ in range(location_count - len(items)))
        self.multiworld.itempool.extend(items)

    def set_rules(self) -> None:
        self.multiworld.completion_condition[self.player] = lambda state: state.has(VICTORY, self.player)

    def fill_slot_data(self) -> dict:
        if self.options.goal.value == 0:
            goal = {"type": "treasure_hunt", "token_id": ITEM_IDS[TREASURE_TOKEN],
                    "required": self.goal_token_count()}
        elif self.options.goal.value == 2:
            goal = {"type": "expand_field", "item_id": ITEM_IDS["Flarlic"], "required": 8}
        elif self.options.goal.value == 3:
            goal = {"type": "rescue_olimar"}
        elif self.options.goal.value == 4:
            goal = {"type": "olimar_shipwreck"}
        elif self.options.goal.value == 5:
            goal = {"type": "defeat_louie"}
        elif self.options.area_unlocks.value == 1:
            goal = {"type": "progressive_areas", "item_id": ITEM_IDS[PROGRESSIVE_AREA],
                    "required": self.goal_area_count()}
        else:
            ids = [ITEM_IDS[p] for p in self.area_items()]
            goal = {"type": "unlock_areas", "item_ids": ids, "required": self.goal_area_count()}
        return {"schema_version": 1, "prototype": True, "goal": goal,
                "creature_activity": self.options.creature_activity.value,
                "areas": [area.name for area in self.active_areas()],
                "area_order": self.area_order_indices(),
                "area_sparklium_requirement": int(self.options.area_sparklium_requirement.value),
                "include_caves": bool(self.options.include_caves.value),
                "individual_cave_keys": bool(self.options.individual_cave_keys.value),
                "cave_mode": (0 if not self.options.include_caves.value else
                              (2 if self.options.individual_cave_keys.value else 1)),
                "dandori_cave_mode": int(self.options.dandori_cave_keys.value),
                "randomize_onions": ("all_except_red", "all", "local")[self.options.randomize_onions.value],
                "treasures": self.active_treasures(),
                "story_markers": self.active_story_markers(),
                "exploration": self.active_exploration(),
                **({"world_check_ids": [m["id"] for m in self.active_world_checks()]} if self.active_world_checks() else {}),
                **({"sparklium_milestones": list(self.active_sparklium_milestones())} if self.active_sparklium_milestones() else {}),
                "story_logic": self.story_enabled(),
                "story_components": {key: bool(getattr(self.options, key).value) for key in
                                     ("onion_logic", "randomize_red_onion", "flarlic_logic", "rescue_logic",
                                      "oatchi_logic", "include_night", "surface_treasures")},
                **({"dandori_preset": {**dandori_values(self.options),
                                      **({"retainWildPikmin": False} if self.options.randomize_red_onion.value else {})}}
                   if self.options.dandori_preset.value else {}),
                "field_capacity": {"initial": 20, "per_flarlic": 10, "maximum": 100}}

    def generate_output(self, output_directory: str) -> None:
        """Emit a per-player .appikmin4 patch manifest (no game files included)."""
        manifest = json.loads(get_data(__package__, "archipelago.json").decode("utf-8"))
        slot_data = self.fill_slot_data()
        placements = []
        for location in sorted(self.get_locations(), key=lambda loc: loc.address or 0):
            if location.address is None or location.item is None:
                continue
            item = location.item
            placements.append({
                "id": location.address,
                "name": location.name,
                "item_id": item.code,
                "item_name": item.name,
                "item_player": item.player,
                "item_player_name": self.multiworld.get_player_name(item.player),
                "flags": int(item.classification),
            })
        payload = {
            "schema_version": 1,
            "game": self.game,
            "world_version": manifest.get("world_version", "1.5.0"),
            "seed": str(self.multiworld.seed_name),
            "player": self.player,
            "slot_name": self.multiworld.get_player_name(self.player),
            "goal": slot_data["goal"],
            "creature_activity": slot_data["creature_activity"],
            "areas": slot_data["areas"],
            "story_logic": slot_data["story_logic"],
            "story_components": slot_data["story_components"],
            **({"dandori_preset": slot_data["dandori_preset"]} if "dandori_preset" in slot_data else {}),
            "locations": placements,
        }
        out_name = self.multiworld.get_out_file_name_base(self.player) + ".appikmin4"
        out_path = Path(output_directory) / out_name
        patch = Pikmin4Patch(
            payload,
            path=str(out_path),
            player=self.player,
            player_name=self.multiworld.get_player_name(self.player),
        )
        patch.write()
