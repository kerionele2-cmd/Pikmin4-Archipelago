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
HAPPY_SKILL_TABLE = "Core/Quest/DT_QuestHappySkill.uasset"
UD_ETC_TABLE = "Core/Quest/DT_QuestUDEtc.uasset"
ANNOUNCE_PRIORITY_TABLE = "Core/UI/DT_AnnouncePriority.uasset"

KEEP_ANNOUNCE_PRIORITY_PREFIXES = (
    "Night_HurryUp",
    "Night_HalfTime",
    "Challenge_Start",
    "Challenge_LastOneMin",
)

SKIP_UD_ETC_EXACT = frozenset({
    "UD_Unlock_DecoPikmin_Demo",
})

HAPPY_SKILL_CLEAR_DEMO = frozenset({
    "UnlockHappySkill_Ride_Demo",
    "UnlockHappySkill_SNIFF",
    "UnlockHappySkill_SWIM",
})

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
    "ActionLock_BuildGimmick",
)

SKIP_DPP_PREFIXES = (
    "Demo/PlayParam/Common/DPP_StateHappy",
    "Demo/PlayParam/Common/DPP_StatePikmin",
    "Demo/PlayParam/Common/DPP_StateAvatar",
    "Demo/PlayParam/Common/DPP_StateGenseiFreeze",
    "Demo/PlayParam/Common/DPP_StateWaterBoxFreeze",
    "Demo/PlayParam/Common/DPP_DiscoveryBuildSlope",
    "Demo/PlayParam/Common/DPP_DiscoveryWallFlexible",
    "Demo/PlayParam/Common/DPP_DiscoveryPiecePick",
    "Demo/PlayParam/Common/DPP_DiscoveryTanebiStation",
    "Demo/PlayParam/Common/DPP_CompleteBuild",
    "Demo/PlayParam/Common/DPP_HappySkill_",
    "Demo/PlayParam/Common/DPP_Night_HowTo",
    "Demo/PlayParam/Common/DPP_LectureCamera",
    "Demo/PlayParam/Common/DPP_LectureDecoPikmin",
    "Demo/PlayParam/Common/DPP_PodTalk_FirstExitCave",
    "Demo/PlayParam/Common/DPP_PodTalk_NightStart2nd",
    "Demo/PlayParam/Common/DPP_PodTalk_NightStart3rd",
    "Demo/PlayParam/Common/DPP_PodTalk_StartSeparation",
    "Demo/PlayParam/Common/DPP_Obore",
    "Demo/PlayParam/Common/DPP_JoinPikmin",
    "Demo/PlayParam/Common/DPP_CollectOnyonTwice",
    "Demo/PlayParam/Common/DPP_CollectPellet_PikminLimitOver",
    "Demo/PlayParam/Common/DPP_CollectTeki_PikminLimitOver",
    "Demo/PlayParam/Common/DPP_Cave_OverPikmin",
    "Demo/PlayParam/Cave/DPP_Cave_OverPikminInCave",
    "Demo/PlayParam/Common/DPP_CollectTekiPod",
    "Demo/PlayParam/Common/DPP_CrushJellyFreeze",
    "Demo/PlayParam/Common/DPP_SuckNectar",
    "Demo/PlayParam/Common/DPP_DiscoveryOnyonCarryBoost",
    "Demo/PlayParam/Common/DPP_DiscoveryOnyonCamp",
    "Demo/PlayParam/Common/DPP_DiscoveryOnyonCarryBlue",
    "Demo/PlayParam/Common/DPP_DiscoveryOnyonCarryIce",
    "Demo/PlayParam/Common/DPP_DiscoveryOnyonCarryPink",
    "Demo/PlayParam/Common/DPP_DiscoveryOnyonCarryPurple",
    "Demo/PlayParam/Common/DPP_DiscoveryOnyonCarryStone",
    "Demo/PlayParam/Common/DPP_DiscoveryOnyonCarryWhite",
    "Demo/PlayParam/Common/DPP_DiscoveryOnyonCarryYellow",
    "Demo/PlayParam/Common/DPP_Discovery_Pongashi",
    "Demo/PlayParam/Common/DPP_Discovery_ChallengeLeafHuman_",
    "Demo/PlayParam/Common/DPP_Discovery_DDBLouie",
    "Demo/PlayParam/Common/DPP_Discovery_DDBOlimar",
    "Demo/PlayParam/Common/DPP_CollectOnyonCarryBoost",
    "Demo/PlayParam/Common/DPP_CollectPellet",
    "Demo/PlayParam/Common/DPP_CollectPod_Kira",
    "Demo/PlayParam/Common/DPP_CollectPod_KiraGensei",
    "Demo/PlayParam/Common/DPP_CollectPod_Tsuyu10",
    "Demo/PlayParam/Common/DPP_SuckHotExtract",
    "Demo/PlayParam/Common/DPP_SuckHotExtractHappy",
    "Demo/PlayParam/Common/DPP_FirstEnter_Challenge",
    "Demo/PlayParam/Common/DPP_FirstEnter_DDB",
    "Demo/PlayParam/Common/DPP_FirstInvasionWasurenaNight",
    "Demo/PlayParam/Common/DPP_HurryUp_DiscoverySafeArea",
    "Demo/PlayParam/Common/DPP_EXCave_ResultTalk",
    "Demo/PlayParam/Common/DPP_DiscoverySurvivor",
    "Demo/PlayParam/Area/Area001/DPP_Area001_Discovery_MadoriRuins",
    "Demo/PlayParam/Area/Area006/DPP_Area006_PodTalk_smell",
    "Demo/PlayParam/Area/Area010/DPP_Area010_Discovery_Chaser",
    "Demo/PlayParam/Area/Area010/DPP_Area010_Discovery_CrackPot",
    "Demo/PlayParam/Area/Area010/DPP_Area010_Discovery_Hari_02",
    "Demo/PlayParam/Area/Area500/DPP_Area500_CombineOnyon",
    "Demo/PlayParam/Area/Area500/DPP_Area500_Tutorial_DiscoveryBuriedOnyon",
    "Demo/PlayParam/Area/Area500/DPP_Area500_Tutorial_DiscoveryJunior",
    "Demo/PlayParam/Area/Area500/DPP_Area500_Tutorial_DiscoverySpaceBus",
    "Demo/PlayParam/Area/Area500/DPP_Area500_Tutorial_CollectTreasure_First",
    "Demo/PlayParam/Area/Area500/DPP_Area500_Tutorial_FallingOtakara",
    "Demo/PlayParam/Area/Area500/DPP_Area500_Tutorial_OnyonBootUp",
    "Demo/PlayParam/Area/Area500/DPP_Area500_Discovery_Treasure_",
    "Demo/PlayParam/Cave/DPP_Cave000_DiscoveryDungeonExit",
    "Demo/PlayParam/Cave/DPP_Cave000_Discovery_Trainer",
    "Demo/PlayParam/Cave/DPP_Cave000_Talk_Smell",
)

SKIP_DPP_UNSAFE = frozenset({
    "Demo/PlayParam/Common/DPP_StatePikminChaser.uasset",
    "Demo/PlayParam/Common/DPP_JoinPikminRed.uasset",
})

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


def _disable_dpp_assets(store, codec) -> list[tuple[str, bytes]]:
    changes: list[tuple[str, bytes]] = []
    for path in sorted(store.files):
        if not path.endswith(".uasset") or path in SKIP_DPP_UNSAFE:
            continue
        if not path.startswith(SKIP_DPP_PREFIXES):
            continue
        dec = codec.decode(path, store.read(store.files[path]))
        content = dec.get("Content")
        if not content or not isinstance(content[0], dict):
            continue
        props = content[0]
        seq = props.get("SequenceAsset")
        if not isinstance(seq, dict) or str(seq.get("AssetPathName", "None")) == "None":
            continue
        seq["AssetPathName"] = "None"
        for fade_key in ("StartFadeOutTime", "StartFadeInTime", "EndFadeOutTime", "EndFadeInTime"):
            if fade_key in props:
                props[fade_key] = 0.0
        changes.append((path, codec.encode(path, dec)))
    return changes


def _clear_quest_demos(store, codec, table_path: str, row_names: frozenset[str]) -> tuple[str, bytes] | None:
    if table_path not in store.files:
        return None
    dec = codec.decode(table_path, store.read(store.files[table_path]))
    rows = dec["Content"][1]["Rows"]
    changed = False
    for name in row_names:
        row = rows.get(name)
        if not row:
            continue
        for key in ("BeginDemoPlayParam", "EndDemoPlayParam"):
            param = row.get(key)
            if isinstance(param, dict) and str(param.get("AssetPathName", "None")) != "None":
                param["AssetPathName"] = "None"
                changed = True
    if not changed:
        return None
    return (table_path, codec.encode(table_path, dec))


CAMERA_FIX_DPP_ASSETS = (
    "Demo/PlayParam/Area/Area004/DPP_Area004_CourseIn.uasset",
    "Demo/PlayParam/Area/Area004/DPP_Area004_PodTalk_Louie.uasset",
    "Demo/PlayParam/Area/Area006/DPP_Area006_CourseIn.uasset",
    "Demo/PlayParam/Area/Area006/DPP_Area006_PodTalk_Louie.uasset",
    "Demo/PlayParam/Common/DPP_ExitCave.uasset",
    "Demo/PlayParam/Common/DPP_DDB_ExitCave.uasset",
    "Demo/PlayParam/Common/DPP_ExCave_ExitCave.uasset",
    "Demo/PlayParam/Common/DPP_GameoverExitCave.uasset",
)


def _fix_coursein_camera_assets(store, codec) -> list[tuple[str, bytes]]:
    """Release fixed camera angle / continue-fade flags on Area004/006 landing, PodTalk, and ExitCave demos.

    SequenceAsset, StartDemoGenerateActorId, EndDemoGenerateActorId, and
    ForcedSuccessQuestNames are preserved so area progression stays intact.
    """
    changes: list[tuple[str, bytes]] = []
    for path in CAMERA_FIX_DPP_ASSETS:
        if path not in store.files:
            continue
        dec = codec.decode(path, store.read(store.files[path]))
        content = dec.get("Content")
        if not content or not isinstance(content[0], dict):
            continue
        props = content[0]
        changed = False
        if props.get("bIsDemoEndCameraFixedAngle") is not False:
            props["bIsDemoEndCameraFixedAngle"] = False
            changed = True
        if "bIsContinueFadeOutWhenSkip" in props and props.get("bIsContinueFadeOutWhenSkip") is not False:
            props["bIsContinueFadeOutWhenSkip"] = False
            changed = True
        if "bDemoEndCameraChangeDisable" in props and props.get("bDemoEndCameraChangeDisable") is not False:
            props["bDemoEndCameraChangeDisable"] = False
            changed = True
        if props.get("bIsDemoEndPlayerCameraReset") is not True:
            props["bIsDemoEndPlayerCameraReset"] = True
            changed = True
        if props.get("ResetPlayerCameraDirType") == "EResetPlayerCameraDirType::ApplySeqCamRot":
            props["ResetPlayerCameraDirType"] = "EResetPlayerCameraDirType::BackPlayerOffset"
            changed = True
        if changed:
            changes.append((path, codec.encode(path, dec)))
    return changes


def _silence_announce_priority(store, codec) -> tuple[str, bytes] | None:
    """Defer repetitive in-field announcement bubbles in DT_AnnouncePriority."""
    if ANNOUNCE_PRIORITY_TABLE not in store.files:
        return None
    dec = codec.decode(ANNOUNCE_PRIORITY_TABLE, store.read(store.files[ANNOUNCE_PRIORITY_TABLE]))
    rows = dec["Content"][1]["Rows"]
    changed = False
    for name, row in rows.items():
        if name.startswith(KEEP_ANNOUNCE_PRIORITY_PREFIXES):
            continue
        if row.get("Priority") != 0 or row.get("DelayFrame", 0.0) < 1.0e16:
            row["Priority"] = 0
            row["DelayFrame"] = 1.0e17
            changed = True
    if not changed:
        return None
    return (ANNOUNCE_PRIORITY_TABLE, codec.encode(ANNOUNCE_PRIORITY_TABLE, dec))


def build_tutorial_skip_changes(
    store,
    codec,
    *,
    skip_tutorials: bool = True,
    skip_cutscenes: bool = True,
    skip_chatter: bool = True,
) -> list[tuple[str, bytes]]:
    """Return encoded (uasset_path, bytes) patches for configurable QoL tutorial/demo skipping."""
    specs = []
    if skip_chatter:
        specs.append((ANNOUNCE_TABLE, lambda name: name not in SKIP_ANNOUNCE_KEEP, False))
    if skip_cutscenes:
        specs.append((DEMO_TABLE, should_skip_demo, False))
    if skip_tutorials:
        specs.append((TUTORIAL_TABLE, should_skip_tutorial, True))
        specs.append((ETC_TABLE, should_skip_etc, False))
    if skip_cutscenes:
        specs.append((UD_ETC_TABLE, lambda name: name in SKIP_UD_ETC_EXACT, False))
    changes: list[tuple[str, bytes]] = []
    for table_path, predicate, check_demos in specs:
        patch = _disable_matching(store, codec, table_path, predicate, check_demos=check_demos)
        if patch is not None:
            changes.append(patch)
    if skip_cutscenes:
        happy_patch = _clear_quest_demos(store, codec, HAPPY_SKILL_TABLE, HAPPY_SKILL_CLEAR_DEMO)
        if happy_patch is not None:
            changes.append(happy_patch)
        changes.extend(_disable_dpp_assets(store, codec))
    # Always keep the landing / ExitCave camera-angle bugfix active.
    changes.extend(_fix_coursein_camera_assets(store, codec))
    if skip_chatter:
        priority_patch = _silence_announce_priority(store, codec)
        if priority_patch is not None:
            changes.append(priority_patch)
    return changes
