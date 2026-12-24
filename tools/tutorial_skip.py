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


def should_skip_demo(row_name: str) -> bool:
    return row_name in SKIP_DEMO_EXACT or row_name.startswith(SKIP_DEMO_PREFIXES)


def build_tutorial_skip_changes(store, codec) -> list[tuple[str, bytes]]:
    """Return encoded (uasset_path, bytes) patches for tutorial/demo skipping."""
    changes: list[tuple[str, bytes]] = []

    if ANNOUNCE_TABLE in store.files:
        dec = codec.decode(ANNOUNCE_TABLE, store.read(store.files[ANNOUNCE_TABLE]))
        rows = dec["Content"][1]["Rows"]
        changed = False
        for row in rows.values():
            if row.get("bEnable"):
                row["bEnable"] = False
                changed = True
        if changed:
            changes.append((ANNOUNCE_TABLE, codec.encode(ANNOUNCE_TABLE, dec)))

    if DEMO_TABLE in store.files:
        dec = codec.decode(DEMO_TABLE, store.read(store.files[DEMO_TABLE]))
        rows = dec["Content"][1]["Rows"]
        changed = False
        for name, row in rows.items():
            if row.get("bEnable") and should_skip_demo(name):
                row["bEnable"] = False
                changed = True
        if changed:
            changes.append((DEMO_TABLE, codec.encode(DEMO_TABLE, dec)))

    return changes
