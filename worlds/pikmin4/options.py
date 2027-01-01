from dataclasses import dataclass, make_dataclass
import json
from pkgutil import get_data

from Options import Choice, FreeText, OptionDict, OptionGroup, PerGameCommonOptions, Range, Toggle

from .settings_rules import prepare_settings


class WorldVersion(FreeText):
    """Expected pikmin4.apworld version. Leave empty to skip version check during generation."""
    display_name = "World Version"
    default = ""


class CreatureActivity(Choice):
    """Set the game's creature activity for this slot. Easy makes creatures calmer."""
    display_name = "Creature Activity"
    option_easy = 0
    option_normal = 1
    option_hard = 2
    default = option_normal


class AreaScope(Choice):
    """Select the areas included in the prototype's AP location pool."""

    display_name = "Area Scope"
    option_first_two = 0
    option_first_three = 1
    option_all_areas = 2
    default = option_first_three


class IncludeOlimar(Toggle):
    """Include experimental Olimar's Shipwreck Tale treasure checks."""


class IncludeCaves(Toggle):
    """Include experimental cave treasure locations/checks."""


class IndividualCaveKeys(Toggle):
    """Use individual cave keys when cave locations are enabled."""


class DandoriCaveKeys(Choice):
    """Lock gray-lid Dandori Challenges (CaveSP*) and orange-lid Dandori Battles (CaveVS*) with AP keys.
    off: unlocked in individual-key mode (locked in global Experimental Cave Access mode).
    grouped: 1 Dandori Challenges Key (all gray lids) + 1 Dandori Battles Key (all orange lids).
    individual: 1 key per CaveSP001..CaveSP012 and CaveVS000..CaveVS005 in active areas."""
    display_name = "Dandori Challenge & Battle Keys"
    option_off = 0
    option_grouped = 1
    option_individual = 2
    default = option_off


class StoryLogic(Toggle):
    """Add story collectibles and experimental requirements for selected locations."""


class StoryComponents(Toggle):
    """Use individual story settings instead of the legacy story_logic setting."""


class OnionLogic(Toggle):
    """Include onion unlocks and onion-based access rules."""


class RandomizeOnions(Choice):
    """Choose how Pikmin Onions are randomized: all (including Red), all_except_red, or local (vanilla/unrandomized)."""
    display_name = "Randomize Pikmin Onions"
    option_all_except_red = 0
    option_all = 1
    option_local = 2
    default = 0


class RandomizeRedOnion(Toggle):
    """Include Red Onion in the AP item pool. Disables wild Pikmin in Dandori presets and requires receiving Onions."""
    display_name = "Randomize Red Onion"


class FlarlicLogic(Toggle):
    """Include eight Flarlic progression items and Flarlic checks."""


class RescueLogic(Toggle):
    """Include rescue unlocks and castaway checks."""


class OatchiLogic(Toggle):
    """Add 3 Progressive Oatchi items (Adult size, Rush, Ride) and lock them live in-game until received."""


class NightChecks(Toggle):
    """Include night expedition checks. Requires rescue logic."""


class SurfaceTreasures(Toggle):
    """Include supplemental Sun-Speckled Terrace treasures."""


class ExplorationChecks(Toggle):
    """Add optional daytime discoveries of entrances, routes and material piles."""


class WildPikminChecks(Toggle):
    """Add wild Pikmin discoveries in enabled caves and Olimar maps."""


class EncounterChecks(Toggle):
    """Add one check per creature encounter slot."""


class Creaturesanity(Toggle):
    """Turn every hostile creature encounter in active areas into an Archipelago check."""
    display_name = "Creaturesanity"


class BreakableChecks(Toggle):
    """Add checks for breakable objects and collectible pellet piles."""


class MechanismChecks(Toggle):
    """Add checks for gates, switches and other interactive mechanisms."""


class DiscoveryChecks(Toggle):
    """Add discovery checks for environmental features and bases."""


class SparkliumChecks(Choice):
    """Add live checks when reaching Sparklium milestones (off, every_100, every_500, every_1000, or area_thresholds)."""
    display_name = "Sparklium Milestone Checks"
    option_off = 0
    option_every_100 = 1
    option_every_500 = 2
    option_every_1000 = 3
    option_area_thresholds = 4
    default = option_off


class AreaUnlocks(Choice):
    """Choose individual area passes or sequential progressive access."""

    option_individual = 0
    option_progressive = 1
    default = option_individual


class AreaSparkliumRequirement(Choice):
    """Choose whether areas also require Pikmin 4's vanilla Sparklium thresholds."""

    display_name = "Area Sparklium Requirement"
    option_vanilla = 0
    option_pass_only = 1
    default = option_vanilla


class AreaOrder(Choice):
    """Randomize the order in which the six main surface areas unlock."""

    display_name = "Area Order"
    option_vanilla = 0
    option_shuffle_later = 1
    option_shuffle_all = 2
    default = option_vanilla


class IncludeCommandPost(Toggle):
    """Include the three Rescue Command Post treasure locations/checks."""


class Goal(Choice):
    """Choose the completion condition."""

    option_treasure_hunt = 0
    option_unlock_areas = 1
    option_expand_field = 2
    option_rescue_olimar = 3
    option_olimar_shipwreck = 4
    option_defeat_louie = 5
    default = option_treasure_hunt


class TreasureGoalPercentage(Range):
    """Percentage of available item slots used for goal tokens in treasure hunt."""

    range_start = 10
    range_end = 100
    default = 50


class AreaGoalPercentage(Range):
    """Percentage of active Area Passes required to complete the unlock_areas goal (e.g. 50, 75, 100)."""

    display_name = "Area Goal Percentage"
    range_start = 10
    range_end = 100
    default = 100


class Randomizer(Choice):
    """Choose whether area access items may be placed in other worlds."""

    option_multiworld = 0
    option_local_progression = 1
    default = option_multiworld


class ItemPlacement(Choice):
    """Choose where this item family can be placed. Inherit uses the legacy distribution."""
    option_inherit = 0
    option_anywhere = 1
    option_local = 2
    option_other = 3
    default = option_inherit


class PassPlacement(ItemPlacement):
    """Placement of area access passes."""


class KeyPlacement(ItemPlacement):
    """Placement of cave access keys."""


class StoryPlacement(ItemPlacement):
    """Placement of onions, Flarlic and story unlocks."""


class TokenPlacement(ItemPlacement):
    """Placement of treasure goal tokens."""


class AutoChecks(Toggle):
    """Derive optional checks from the map randomizer settings."""


class DandoriPreset(Toggle):
    """Include Dandori settings in slot data for the separate Dandori runner."""


@dataclass
class BasePikmin4Options(PerGameCommonOptions):
    # 1. Goal & Difficulty
    goal: Goal
    treasure_goal_percentage: TreasureGoalPercentage
    area_goal_percentage: AreaGoalPercentage
    creature_activity: CreatureActivity

    # 2. Areas & Access
    area_scope: AreaScope
    area_unlocks: AreaUnlocks
    area_sparklium_requirement: AreaSparkliumRequirement
    area_order: AreaOrder
    include_caves: IncludeCaves
    individual_cave_keys: IndividualCaveKeys
    dandori_cave_keys: DandoriCaveKeys
    include_olimar: IncludeOlimar
    include_command_post: IncludeCommandPost
    include_night: NightChecks

    # 3. Pikmin & Story
    randomize_onions: RandomizeOnions
    onion_logic: OnionLogic
    randomize_red_onion: RandomizeRedOnion
    flarlic_logic: FlarlicLogic
    rescue_logic: RescueLogic
    oatchi_logic: OatchiLogic
    surface_treasures: SurfaceTreasures
    story_components: StoryComponents
    story_logic: StoryLogic

    # 4. Extra Checks
    creaturesanity: Creaturesanity
    encounter_checks: EncounterChecks
    exploration_checks: ExplorationChecks
    wild_pikmin_checks: WildPikminChecks
    breakable_checks: BreakableChecks
    mechanism_checks: MechanismChecks
    discovery_checks: DiscoveryChecks
    sparklium_checks: SparkliumChecks

    # 5. Item Placement
    randomizer: Randomizer
    pass_placement: PassPlacement
    key_placement: KeyPlacement
    story_placement: StoryPlacement
    token_placement: TokenPlacement

    # 6. Map Randomizer (Dandori)
    dandori_preset: DandoriPreset
    auto_checks: AutoChecks

    # Compatibility
    world_version: WorldVersion


PIKMIN4_OPTION_GROUPS = [
    OptionGroup("Goal & Difficulty", [Goal, TreasureGoalPercentage, AreaGoalPercentage, CreatureActivity]),
    OptionGroup("Areas & Access", [AreaScope, AreaUnlocks, AreaSparkliumRequirement, AreaOrder,
                                   IncludeCaves, IndividualCaveKeys, DandoriCaveKeys,
                                   IncludeOlimar, IncludeCommandPost, NightChecks]),
    OptionGroup("Pikmin & Story", [RandomizeOnions, OnionLogic, RandomizeRedOnion, FlarlicLogic, RescueLogic,
                                   OatchiLogic, SurfaceTreasures, StoryComponents, StoryLogic]),
    OptionGroup("Extra Checks", [Creaturesanity, EncounterChecks, ExplorationChecks, WildPikminChecks,
                                 BreakableChecks, MechanismChecks, DiscoveryChecks, SparkliumChecks]),
    OptionGroup("Item Placement", [Randomizer, PassPlacement, KeyPlacement, StoryPlacement, TokenPlacement]),
    OptionGroup("Map Randomizer (Dandori)", [DandoriPreset, AutoChecks], start_collapsed=True),
]


DANDORI_SCHEMA = json.loads(get_data(__package__, "dandori_options.json").decode("utf-8"))


def dandori_option(row):
    default = row["default"]
    attrs = {"__module__": __name__, "__doc__": row["description"], "display_name": row["label"]}
    if type(default) is bool:
        base = Toggle
        attrs["default"] = int(default)
    elif type(default) is dict:
        base = OptionDict
        attrs["default"] = {}
    elif type(default) is int:
        base = Range
        attrs["range_start"] = -999 if row["key"] == "randMaterialPiles" else 0
        attrs["range_end"] = (200 if row["key"].endswith(("MultiplierMin", "MultiplierMax")) else
                              8 if row["key"] == "startingFlarlics" else
                              100 if row["key"] in ("creatureDropChance", "bossDropChance",
                                                    "asInfiniteChance", "objectDropChance") else 999)
        attrs["default"] = default
    else:
        base = Choice
        attrs.update(option_even=0, option_low_weighted=1, default=0)
    return type("Dandori" + row["key"], (base,), attrs)


Pikmin4Options = make_dataclass("Pikmin4Options",
    [(row["option"], dandori_option(row)) for row in DANDORI_SCHEMA],
    bases=(BasePikmin4Options,), namespace={"__module__": __name__})

PIKMIN4_OPTION_GROUPS[-1].options.extend(
    Pikmin4Options.__annotations__[row["option"]] for row in DANDORI_SCHEMA
)


def dandori_values(options):
    values = {}
    for row in DANDORI_SCHEMA:
        value = getattr(options, row["option"]).value
        if type(row["default"]) is bool:
            value = bool(value)
        elif row["key"] == "randIntFunction":
            value = "lowWeighted" if value else "even"
        values[row["key"]] = value
    defaults = {row["key"]: row["default"] for row in DANDORI_SCHEMA}
    return prepare_settings(values, defaults)
