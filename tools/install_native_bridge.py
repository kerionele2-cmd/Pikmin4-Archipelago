"""Copy the project bridge into the pinned Pluckomp runtime source tree."""

from pathlib import Path
import hashlib
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PLUCKOMP = ROOT / "external" / "Pluckomp"
COMMIT = "d765b7c22db37c92f94e236d0171542f94248b27"
PREVIOUS = {
    "p4ap_boot.c": "e1ac3a1565c4d06d6282b968eba2d4ec85c26135ff95f5143d9d796991725bb0",
    "p4ap_boot.h": "c0c99ed2897d8825ae0d00f3a89db4d27fb8a090549831ad1f2ba764455eccdb",
}
INTERMEDIATE_BOOT = "c0d53aff6f9f29495b95f2c8517a2a4e7cb83535ba0ea8c8e81b0d9c34b7aa79"
INSTALLED_REVISION = {
    "p4ap_boot.c": "080c852449f69e2008b0079b15b9ec28df047cb1dc3653862a704b7941b42ecd",
    "p4ap_bridge.c": "ba2d223d1ad98d604adbc4abaaee3a199e9b651e398fff210f46b6a1ce73895a",
    "p4ap_bridge.h": "b45ea19b232bb84851be42b7655f5230b8a12c7f7a59bf960fe95631990e47e9",
}
JOURNAL_REVISION = {
    "p4ap_boot.c": "89a861ba33db948590e21833ed78fde0f80c91c3db671b1987841783d3e429d7",
    "p4ap_bridge.c": "a735ce323c0db191ac6fc818a7a9f45c9323badc9419bd5a6114a1fceab9950f",
    "p4ap_bridge.h": "f69d96f420c4c834808360b821e137593c5a5bcbc82abfca659da522da173b31",
}
LAYOUT_REVISION = "7a8a32abdad35033c21aa45dad07f8664703d2ce08e4cf76360748eab73bf6af"
TITLE_PREVIOUS = {
    "p4ap_boot.c": "4f827febf24200e9f0d31424dde17c99537350cb5b759ae93524cecaf65cc8e2",
    "p4ap_boot.h": "8f75f99f5b2e08bc8a3aba56f4c9a3c230a3e5be8788648b8782005c5888d23b",
}
TITLE_LAYOUT_PREVIOUS = "43d68a07a91215de52f068d7ecfbee729de889c0f358c29058336bef705e45cf"
FLORAL_PREVIOUS = "bf26a3799036c7def1c5bd9fefa2ca5be9e178d65fc507dc3560a3dda339ed17"
SPRITE_PREVIOUS = "3a52ba0c435bab4661d3ee8d4e162f74594434db1f03b0fb9ed82a221191a7f8"
ANIMATION_PREVIOUS = "ef62708fccdcad5ad5f9077018b34eb2be14771f60014f55fdd18292d70c10e9"
FLORAL_ANIMATION_PREVIOUS = "339ce216ce64bb7c22f22384f738f5fd589fc8a1b5e18e01ae6390fcd40633ab"
UI_REVISION = {'p4ap_boot.c': '3679bcbf1ea3cd81929c4f1ebc824b833880f3d76265da9a0d00a3a66e51f9dd', 'p4ap_title_menu.inc': '262328cda3b81a04ed89e5c43658c09402db694511fd785c4b66029d4fb204d9'}
BRIEFING_PREVIOUS = "7c8074bde96b31e1ea812e1fff9e906be78ea6aa7ade531ada8b0f9c682a1ef3"
BRIEFING_MATCH_PREVIOUS = "5cda71c8cf43536e253f85bfd3073ba40245d42d6a43c6983d7ffef8576fee2f"
BRIEFING_SCAN_PREVIOUS = "bf4fc57e8fb4a7516551cf6d829eeab5aea01f37a076d2797269afa32278a343"
BRIEFING_NOLAG_PREVIOUS = "ab9c8c608d35a80052b8596c2b75e61536a340458500d686ac9b9df258b0c0b0"
BRIEFING_FASTSCAN_PREVIOUS = "ea4d5aaf1450d95aa7c0ad2a9df3105814e1137dc6366166241a00cf9b0c1944"
BRIEFING_INCREMENTAL_PREVIOUS = "e406e2102b8ae608fc4f8c8839dd2ed5529b95123e2e075c5784d2b24a973f95"
BRIEFING_WRAP_PREVIOUS = "763bc38366c277e539ff0b434b2976212c824b4fcf26ac992c691d16c16a7923"
BRIEFING_ICON_PREVIOUS = "d3cce2efbbc10bfe79ce04e2db940309f4bccdc3d388b64614575ce952434ea7"
BRIEFING_512_PREVIOUS = "dd48a463bfee61875de482b9ac95b1d1c7dfc14c87ea1690a41a74a277030c1f"
BRIEFING_ROTATE_PREVIOUS = "bd465d1622f2a3aa3fcfd5c21706fe7a0df929669d459ad19375359ec2b5ddba"
BRIEFING_OPT_PREVIOUS = "c97a8cca148417330d52f862fe00975ae67e89192145a0cd1e6acdbde284a832"
BRIEFING_LOGO_PREVIOUS = "a92b54f6edae02c506c15399a921beecd35d4fc2b237a7b16a7803b4849dd9d6"
BRIEFING_BATCH_PREVIOUS = "6953dad6671047d3865d4d5e17689c0c7947341ac3ed82eb47063ff1aca93e97"
BRIEFING_SHEPHERD_PREVIOUS = "692cfffc51bdfd5fb03b2cb8a0f57f9c22c52e06321a43a74869131244f9cab3"
BRIEFING_VT_PREVIOUS = "e0eec6a3946d240386d3e1156078dedae3cd576ab1a79b03be2c7af6187d11f6"
BRIEFING_BAKED_PREVIOUS = "eb3d32e51c799807fe2da674dd04db3414c86252bce4225d7e2eb4bcfefd9cde"
GIVE_TREASURE_PREVIOUS = "db6bc8cfd886b4048b25cf973305ae91513e820b2dba9486c34a78b565168ecd"
GIVE_TREASURE_QUEUE_PREVIOUS = "b4b9eea6f50a83eefb0a9916be317d6e7b95ff76fc18999a9c09db80b9cdbbcd"
GIVE_TREASURE_LOG_PREVIOUS = "ef8b6b5174391130825473f78c7e8b950a58b9c20682bea7c1071e222d291ad3"
CREATURESANITY_PREVIOUS = "f8e24be92d2bf468a240c1fdc78711c5ad2f0e834afbec583af6848e539c6d93"
CREATURESANITY_OPT_PREVIOUS = "ab86bdf3e56e2233347f2905871505061e2f8b878d3462ca2ee837cf44a161bf"
CREATURESANITY_LOG_PREVIOUS = "a7ef9fc9193a4c843a31028e1a10825eea616ac5513705e2e04b757fbc57a0ed"
FLOW_TITLE_PREVIOUS = "98a8013b7f3baee7673d129f1469fec5c1eda603bec6a193f5a6f21f2364d87b"
FLOW_LOG_PREVIOUS = "ef2877914a6e0fb201cdc5ea51e47e04f0476607d4a03bf130fc0af87f1c1aec"
COLLECT_LOG_PREVIOUS = "fefb3aa2d9302b78367256cc9cff1e20cddacb2493011996e7335fa4b440dadf"
FFIELD_LAYOUT_PREVIOUS = "b297a63a355cf2affaa84728ba4c0d79c09c5f71cb24533dc6bdf12c27f1f49b"
STORY_DUMP_PREVIOUS = "f8e6d35d89a1ed6c2a23f5c77c7899851a3cb6c4dde99d11980204f4392889d1"
FLARLIC_KIRA_PREVIOUS = "6668344c0a10964a53ade4d66576dcc927b044426dcfdb8eb0b9e443e5e84cd0"
AREA_LOCK_PREVIOUS = "65fa2a191a49c0676109aff289ccf24623bc0ed938de31a59126f52416cfaac3"
LOGO_FADE_PREVIOUS = "18ca6fd10a810a9b2ba30ba4f3f90d67dfbe852d0b1953596aaebe093c0ec11d"
TEST_KIRA_PREVIOUS = "a49be67cbd8afd6288ed93ec8bb064c91ecde17842594f7f0172cc0bc2d1e3dd"
TEST_CLEAR_PREVIOUS = "f785cc955555938d052f723e540e47b0c7065f53a12ef704108d735401ee94a0"
SAVE_READY_PREVIOUS = "3d4b20b1bfe077e6c02d1cb21e4310588589e0fa1b96ebdd14b7c6f895cb0ec1"
PERSIST_KIRA_PREVIOUS = "517c74a4eb669909542d7117985f7cc104a141f4f2219a9ec3253a4f635c380e"
DISABLE_GT_PREVIOUS = "84ab0d79acc517ef5d4f75e23a491f814e558794627004e21c036b52b172c432"
UP_UINT8_PREVIOUS = "a996b54b8c746277710297dfc5fe3bc39b48c7d5d6ec67c4c4309d19c1587c90"
SAVEROOT_DUMP_PREVIOUS = "a5226f582759c32425aeefcd2ba27ab88bafb62e5e45c0b0e343fdca800c96b0"
MGR_DUMP_PREVIOUS = "3be934cfdde87141339c33a54ba2afb0cf96a4e9d5eb95d3d93b316a92a684e7"
HUD_DUMP_PREVIOUS = "11d5b097dcff1f13583f60354c6cae4462d9f905b5ca2556484a3f3f77838e6d"
GI_GM_DUMP_PREVIOUS = "0662e9ca2648ae840dae88a018df9bd02aed6f0acf43dfd907cdde79c042033e"
GS_SLOW_PREVIOUS = "c0a7f57a690909f0b6937227713c59aeb9673716ce975fdc4dfcfd1b9b1f039f"
NO_GOBJ_PREVIOUS = "dd856ebed20d60fa82d3516ceb745f2334f7fda91578601961214dcb4be4612e"
FAME_RAW_PREVIOUS = "4b29b732b5f5eae5ad7eff8118b3e8db499109844a704ffdf73d8196c42f6be6"
ADD_SPARK_PREVIOUS = "d829f9c6dd37f4cf3f21ffcfea7145c17ebccaa44a71fd4d6a6398fd16380601"
TOAST_V1_PREVIOUS = "a430529bfcf28850e2bcedeff51b1aae6258a12a46744a5074c27f0b43d25ded"
TOAST_POS_PREVIOUS = "43bc29364a41259223d812c668c69c8b8691b78b05442af8014789ee6c798b31"
SPARK_DELIVERY_PREVIOUS = "0b5aef658688dbcb841e80bfaa79769687680ec5c455119686b4f207032d8971"
CREATURE_LIVE_PREVIOUS = "452fbf5053e7d9ebdf905cd2b557e61edea4a54b6d781eb93a39bec70a7d02c5"
RESCUE_HOOK_PREVIOUS = "ffff8a97f9df8de9c957a2f180b84f201faae5232f35800ca4f745819926e7bd"
BOOT_H_ICON_PREVIOUS = "f3e203228709e04d6ae02c97daa69e5695640f53da3281d29ca273717261cbc0"
BOOT_H_TOAST_PREVIOUS = "e09baf1fbbec98d9195d794367df397b537ffb003f9714fd2197f90331755273"
TITLE_MENU_PREVIOUS = {
    "p4ap_boot.c": "5f42813fbe4263f3aaf11c2f299b1911b636d6451b75e1b5ab82f241976e0e72",
    "p4ap_boot.h": "a5c6bdb7cb1d9d649bb2969ee7e77685713c400e556cf35e6085fa032092b0fb",
    "p4ap_title_menu.inc": "c5e818d4fde97443617320a46d4ad917de00246f6d69240318ab13036e6d3584",
}


def install_title_panel() -> None:
    path = PLUCKOMP / "runtime" / "gfx_present.c"
    original = subprocess.check_output(
        ["git", "-C", str(PLUCKOMP), "show", "HEAD:runtime/gfx_present.c"], text=True, encoding="utf-8"
    )
    replacements = (
        ('#include "fps_overlay.h"', '#include "fps_overlay.h"\n#include "p4ap_boot.h"'),
        ('PANEL_MENU, PANEL_FPS, PANEL_OSK, PANELS', 'PANEL_MENU, PANEL_FPS, PANEL_OSK, PANEL_P4AP, PANEL_P4AP_ICON, PANEL_P4AP_TOAST, PANELS'),
        ('    if (fps_overlay_layout(sw, sh, &x, &y, &mw, &mh)',
         '    if (p4ap_title_layout(sw, sh, &x, &y, &mw, &mh) &&\n'
         '        stage_panel(PANEL_P4AP, slot, p4ap_title_paint, mw, mh, bgra))\n'
         '        blend_panel(cb, dst, PANEL_P4AP, slot, x, y, mw, mh, 1);\n'
         '    if (p4ap_icon_layout(sw, sh, &x, &y, &mw, &mh) &&\n'
         '        stage_panel(PANEL_P4AP_ICON, slot, p4ap_icon_paint, mw, mh, bgra))\n'
         '        blend_panel(cb, dst, PANEL_P4AP_ICON, slot, x, y, mw, mh, 1);\n'
         '    if (p4ap_toast_layout(sw, sh, &x, &y, &mw, &mh) &&\n'
         '        stage_panel(PANEL_P4AP_TOAST, slot, p4ap_toast_paint, mw, mh, bgra))\n'
         '        blend_panel(cb, dst, PANEL_P4AP_TOAST, slot, x, y, mw, mh, 1);\n'
         '    if (fps_overlay_layout(sw, sh, &x, &y, &mw, &mh)'),
    )
    patched = original
    for before, after in replacements:
        if patched.count(before) != 1:
            raise SystemExit("Unexpected Pluckomp presentation source")
        patched = patched.replace(before, after, 1)
    current = path.read_text(encoding="utf-8")
    if current not in (original, patched):
        raise SystemExit(f"Refusing to overwrite modified file: {path}")
    path.write_text(patched, encoding="utf-8", newline="\n")


def install_title_action() -> None:
    path = PLUCKOMP / "runtime" / "game_settings.c"
    original = subprocess.check_output(
        ["git", "-C", str(PLUCKOMP), "show", "HEAD:runtime/game_settings.c"], text=True, encoding="utf-8"
    )
    current = path.read_text(encoding="utf-8")
    digest = hashlib.sha256(current.encode()).hexdigest()
    if current != original and digest != "3cda96695cd34698fb0a10b1cae058c3178cbdea5770cadee91f8fa4b83ac4ce":
        raise SystemExit(f"Refusing to overwrite modified file: {path}")
    path.write_text(original, encoding="utf-8", newline="\n")


def install_title_input() -> None:
    path = PLUCKOMP / "runtime" / "ov_hid.c"
    original = subprocess.check_output(
        ["git", "-C", str(PLUCKOMP), "show", "HEAD:runtime/ov_hid.c"], text=True, encoding="utf-8"
    )
    anchor = "        input_poll(&in);"
    if original.count(anchor) != 1:
        raise SystemExit("Unexpected Pluckomp input source")
    patched = original.replace('#include "input.h"', '#include "input.h"\n#include "p4ap_boot.h"', 1)
    if '#include "p4ap_boot.h"' not in patched:
        raise SystemExit("Unexpected Pluckomp input includes")
    patched = patched.replace(anchor, anchor + "\n        p4ap_title_filter(&in.buttons, &in.lx, &in.ly);", 1)
    if path.read_text(encoding="utf-8") not in (original, patched):
        raise SystemExit(f"Refusing to overwrite modified file: {path}")
    path.write_text(patched, encoding="utf-8", newline="\n")


def install_slot_nickname() -> None:
    path = PLUCKOMP / "runtime" / "ov_system.c"
    original = subprocess.check_output(
        ["git", "-C", str(PLUCKOMP), "show", "HEAD:runtime/ov_system.c"], text=True, encoding="utf-8"
    )
    anchor = '        memset(out, 0, 33);\n        memcpy(out, "Local", 5);'
    replacement = (
        '        memset(out, 0, 33);\n'
        '        const char *nick = getenv("P4AP_SLOT_NAME");\n'
        '        if (nick && *nick) {\n'
        '            size_t len = strlen(nick);\n'
        '            if (len > 32) len = 32;\n'
        '            memcpy(out, nick, len);\n'
        '        } else {\n'
        '            memcpy(out, "Local", 5);\n'
        '        }'
    )
    if original.count(anchor) != 1:
        raise SystemExit("Unexpected Pluckomp ov_system.c source")
    patched = original.replace(anchor, replacement, 1)
    if path.read_text(encoding="utf-8") not in (original, patched):
        raise SystemExit(f"Refusing to overwrite modified file: {path}")
    path.write_text(patched, encoding="utf-8", newline="\n")


def ensure_pluckomp_checkout() -> None:
    if (PLUCKOMP / ".git").exists():
        return
    if PLUCKOMP.exists() and any(PLUCKOMP.iterdir()):
        raise SystemExit(
            f"{PLUCKOMP} exists but is not a git checkout. Remove it or clone Pluckomp v0.4.0 there."
        )
    if not shutil.which("git"):
        raise SystemExit(
            "Git is required to download Pluckomp v0.4.0 source automatically. "
            "Install git and retry."
        )
    PLUCKOMP.parent.mkdir(parents=True, exist_ok=True)
    print(f"Cloning Pluckomp v0.4.0 into {PLUCKOMP}...", flush=True)
    subprocess.run(
        [
            "git",
            "clone",
            "--branch",
            "v0.4.0",
            "--depth",
            "1",
            "https://github.com/TheDemandingNinja/Pluckomp.git",
            str(PLUCKOMP),
        ],
        check=True,
    )


def main() -> None:
    ensure_pluckomp_checkout()
    head = subprocess.check_output(["git", "-C", str(PLUCKOMP), "rev-parse", "HEAD"], text=True).strip()
    if head != COMMIT:
        raise SystemExit("Pluckomp checkout does not match v0.4.0")
    for name in ("p4ap_bridge.c", "p4ap_bridge.h", "p4ap_boot.c", "p4ap_boot.h", "p4ap_area.h", "p4ap_title_sprite.h", "p4ap_logo_icon.h", "p4ap_title_menu.inc"):
        destination = PLUCKOMP / "runtime" / name
        source = ROOT / "native" / name
        if destination.exists() and destination.read_bytes() != source.read_bytes():
            digest = hashlib.sha256(destination.read_bytes()).hexdigest()
            if digest not in (PREVIOUS.get(name), INSTALLED_REVISION.get(name), JOURNAL_REVISION.get(name), TITLE_PREVIOUS.get(name), TITLE_MENU_PREVIOUS.get(name), UI_REVISION.get(name)) and not (
                name == "p4ap_boot.c" and digest == LAYOUT_REVISION
            ) and not (
                name == "p4ap_boot.c" and digest == INTERMEDIATE_BOOT
            ) and not (
                name == "p4ap_boot.c" and digest == TITLE_LAYOUT_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == FLORAL_PREVIOUS
            ) and not (
                name == "p4ap_title_sprite.h" and digest == SPRITE_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == ANIMATION_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == FLORAL_ANIMATION_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == BRIEFING_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == BRIEFING_MATCH_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == BRIEFING_SCAN_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == BRIEFING_NOLAG_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == BRIEFING_FASTSCAN_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == BRIEFING_INCREMENTAL_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == BRIEFING_WRAP_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == BRIEFING_ICON_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == BRIEFING_512_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == BRIEFING_ROTATE_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == BRIEFING_OPT_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == BRIEFING_LOGO_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == BRIEFING_BATCH_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == BRIEFING_SHEPHERD_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == BRIEFING_VT_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == BRIEFING_BAKED_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == GIVE_TREASURE_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == GIVE_TREASURE_QUEUE_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == GIVE_TREASURE_LOG_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == CREATURESANITY_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == CREATURESANITY_OPT_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == CREATURESANITY_LOG_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == FLOW_TITLE_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == FLOW_LOG_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == COLLECT_LOG_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == FFIELD_LAYOUT_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == STORY_DUMP_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == FLARLIC_KIRA_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == AREA_LOCK_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == LOGO_FADE_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == TEST_KIRA_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == TEST_CLEAR_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == SAVE_READY_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == PERSIST_KIRA_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == DISABLE_GT_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == UP_UINT8_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == SAVEROOT_DUMP_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == MGR_DUMP_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == HUD_DUMP_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == GI_GM_DUMP_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == GS_SLOW_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == NO_GOBJ_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == FAME_RAW_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == ADD_SPARK_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == TOAST_V1_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == TOAST_POS_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == SPARK_DELIVERY_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == CREATURE_LIVE_PREVIOUS
            ) and not (
                name == "p4ap_boot.c" and digest == RESCUE_HOOK_PREVIOUS
            ) and not (
                name == "p4ap_boot.h" and digest == BOOT_H_ICON_PREVIOUS
            ) and not (
                name == "p4ap_boot.h" and digest == BOOT_H_TOAST_PREVIOUS
            ):
                raise SystemExit(f"Refusing to overwrite modified file: {destination}")
        shutil.copyfile(source, destination)
    state_file = PLUCKOMP / "runtime" / "game_state.c"
    content = state_file.read_text(encoding="utf-8")
    include = '#include "p4ap_boot.h"'
    call = '    p4ap_observe_boot(s);\n'
    anchor = '    uint32_t s = *(const uint32_t *)(uintptr_t)(c->x[0] + SEQ_STATE);\n'
    if include not in content:
        if content.count(anchor) != 1:
            raise SystemExit("Unexpected Pluckomp game state source")
        content = content.replace('#include "host.h"', '#include "host.h"\n' + include, 1)
        content = content.replace(anchor, anchor + call, 1)
        state_file.write_text(content, encoding="utf-8", newline="\n")
    elif call not in content:
        raise SystemExit("Unexpected existing AP integration")
    content = state_file.read_text(encoding="utf-8")
    menu_call = "    p4ap_update_title_menu(c);\n"
    if menu_call not in content:
        if content.count(call) != 1:
            raise SystemExit("Unexpected title update point")
        content = content.replace(call, call + menu_call, 1)
        state_file.write_text(content, encoding="utf-8", newline="\n")
    adapter = "    p4ap_install_game_adapter();\n"
    anchor = "    debug_install();"
    if adapter not in content:
        if content.count(anchor) != 1:
            raise SystemExit("Unexpected Pluckomp adapter installation point")
        pos = content.index("\n", content.index(anchor)) + 1
        content = content[:pos] + adapter + content[pos:]
        state_file.write_text(content, encoding="utf-8", newline="\n")
    install_title_panel()
    install_title_action()
    install_title_input()
    install_slot_nickname()
    from install_map_adapter import install_map_adapter
    install_map_adapter()
    print("Native bridge, area-pass adapter and title panel installed.")


if __name__ == "__main__":
    main()
