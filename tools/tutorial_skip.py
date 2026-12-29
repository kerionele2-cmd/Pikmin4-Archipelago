"""Disable repetitive Pikmin 4 v2.0.0 field tutorial chatter and discovery cutscenes.

Targets only safe non-progression triggers inside:
  - Core/Quest/DT_QuestAnnounceTrigger.uasset (in-field announcements/hints)
  - Core/Quest/DT_QuestDemoTrigger.uasset (selected discovery/guide demos)

On-screen control prompts (DT_UITutorialGuide, DT_UIOptionActionGuideParameter)
and story/unlock triggers (LastBoss, AllSurvivor, UnlockMenuTalk, Equipment,
TotsugekiFue, HappySkill) are intentionally left untouched.
"""

from __future__ import annotations

ANNOUNCE_TABLE = "Core/Quest/DT_QuestAnnounceTrigger.uasset"
DEMO_TABLE = "Core/Quest/DT_QuestDemoTrigger.uasset"
TUTORIAL_TABLE = "Core/Quest/DT_QuestTutorial.uasset"
ETC_TABLE = "Core/Quest/DT_QuestEtc.uasset"

SKIP_DEMO_PREFIXES = (
    "Quest_Demo_Collect_OnyonCarryBoost",
    "Quest_Demo_DiscoveryOnyon_",
    "Quest_Demo_Area500_TalkTo_",
)

SKIP_DEMO_EXACT = frozenset({
    "Quest_Demo_ExitCaveOverPikmins",
    "Quest_Demo_AddUniteOnyonNum",
    "Quest_Demo_StatePikminHappy",
    "Quest_Demo_StateCharmPikminHappy",
    "Quest_Demo_IsJoinWingPikmin",
    "Quest_Demo_DiscoveryMadoriRuins",
    "Quest_Demo_Area010_Discovery_Chaser",
})

SKIP_TUTORIAL_PREFIXES = (
    "Tutorial_Announce_",
)

SKIP_TUTORIAL_EXACT = frozenset()

SKIP_TUTORIAL_UNSAFE = frozenset({
    "Tutorial_Announce_PullOpenPipe",
    "Tutorial_Announce_GuideSpeak",
    "Tutorial_Announce_GuideSpeak_UnlockExcavationCreate",
    "Tutorial_Announce_SerchCave",
    "Tutorial_Announce_Excavation",
    "Tutorial_Announce_RescueTrainer",
    "Tutorial_Announce_PromptExit",
    "Tutorial_Announce_NukuPikminHead1",
    "Tutorial_Announce_SearchTreasure_A",
    "Tutorial_Announce_SearchTreasure_B",
    "Tutorial_Announce_SearchTreasure_C",
})

SKIP_ANNOUNCE_KEEP = frozenset({
    "Quest_AnnounceTrigger_PullOutPikmin",
})

SKIP_ETC_PREFIXES = (
    "Check_Areaguide_",
    "Quest_Generator_Areaguide_",
    "HighlightControlGuide_",
)

_UNSAFE_QUEST_TOKENS = (
    "Unlock",
    "FastTravel",
    "WorkRestriction",
    "ToggleLock",
    "JoinRescueTrainer",
)


def should_skip_demo(row_name: str) -> bool:
    return row_name in SKIP_DEMO_EXACT or row_name.startswith(SKIP_DEMO_PREFIXES)


def should_skip_tutorial(row_name: str) -> bool:
    if row_name in SKIP_TUTORIAL_UNSAFE:
        return False
    return row_name in SKIP_TUTORIAL_EXACT or row_name.startswith(SKIP_TUTORIAL_PREFIXES)


def should_skip_etc(row_name: str) -> bool:
    return row_name.startswith(SKIP_ETC_PREFIXES)


def _is_safe_to_disable(row: dict, check_demos: bool = False) -> bool:
    if row.get("Type") == "EQuestType::Main":
        return False
    linked = list(row.get("BeginQuestNames") or []) + list(row.get("EndQuestNames") or [])
    for target in linked:
        text = str(target)
        if any(tok in text for tok in _UNSAFE_QUEST_TOKENS):
            return False
    if check_demos:
        for key in ("BeginDemoPlayParam", "EndDemoPlayParam"):
            param = row.get(key)
            if isinstance(param, dict) and str(param.get("AssetPathName", "None")) != "None":
                return False
    return True


def _disable_matching(store, codec, table_path: str, predicate, check_demos: bool = False) -> tuple[str, bytes] | None:
    if table_path not in store.files:
        return None
    dec = codec.decode(table_path, store.read(store.files[table_path]))
    rows = dec["Content"][1]["Rows"]
    changed = False
    for name, row in rows.items():
        if row.get("bEnable") and predicate(name) and _is_safe_to_disable(row, check_demos=check_demos):
            row["bEnable"] = False
            changed = True
    if not changed:
        return None
    return (table_path, codec.encode(table_path, dec))


def build_tutorial_skip_changes(store, codec) -> list[tuple[str, bytes]]:
    """Return encoded (uasset_path, bytes) patches for tutorial/demo skipping."""
    specs = (
        (ANNOUNCE_TABLE, lambda name: name not in SKIP_ANNOUNCE_KEEP, False),
        (DEMO_TABLE, should_skip_demo, False),
        (TUTORIAL_TABLE, should_skip_tutorial, True),
        (ETC_TABLE, should_skip_etc, False),
    )
    changes: list[tuple[str, bytes]] = []
    for table_path, predicate, check_demos in specs:
        patch = _disable_matching(store, codec, table_path, predicate, check_demos=check_demos)
        if patch is not None:
            changes.append(patch)
    return changes
