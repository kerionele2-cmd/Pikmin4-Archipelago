"""Self-contained builder for pluckomp-ap.exe using a user's Pluckomp 0.4.0–0.4.3 install.

Supports both Pikmin 4 v2.0.0 (v327680) and v2.0.1 (v393216) automatically.
Needs no git checkout, no external Python, and no external compiler: it patches
the 6 runtime files in memory from ``<install>/work/src/runtime`` into an
isolated staging directory, adds the bundled ``native/`` bridge files, and
compiles/links using Pluckomp's own installed toolchain.
"""

from __future__ import annotations

import filecmp
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

NATIVE_FILES = (
    "p4ap_bridge.c",
    "p4ap_bridge.h",
    "p4ap_boot.c",
    "p4ap_boot.h",
    "p4ap_area.h",
    "p4ap_offsets.h",
    "p4ap_title_sprite.h",
    "p4ap_logo_icon.h",
    "p4ap_title_menu.inc",
    "p4ap_maps.h",
)

SUPPORTED_PLUCKOMP = ("0.4.0", "0.4.1", "0.4.2", "0.4.3")
SUPPORTED_GAME_VERSIONS = {
    "327680": ("2.0.0", "0100B7C00933A800-v327680", []),
    "393216": ("2.0.1", "0100B7C00933A800-v393216", ["-DP4AP_GAME_201"]),
}

STAMP_NAME = "p4ap-build.json"


def native_build_signature(native_dir: Path | None = None) -> str:
    """Deterministic SHA-256 over bundled native/ source files."""
    nat = Path(native_dir) if native_dir is not None else default_native_dir()
    h = hashlib.sha256()
    for name in NATIVE_FILES:
        path = nat / name
        h.update(name.encode("utf-8") + b"\0")
        if path.is_file():
            h.update(path.read_bytes())
        else:
            h.update(b"<MISSING>")
        h.update(b"\0")
    return h.hexdigest()


def read_build_stamp(game_exe: Path) -> dict | None:
    stamp_path = Path(game_exe).resolve().parent / STAMP_NAME
    if not stamp_path.is_file():
        return None
    try:
        data = json.loads(stamp_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def is_recomp_outdated(game_exe: Path, native_dir: Path | None = None) -> tuple[bool, str]:
    """Return (outdated, reason) where reason is ok|missing_exe|missing_stamp|hash_mismatch."""
    exe = Path(game_exe)
    if not exe.is_file():
        return True, "missing_exe"
    stamp = read_build_stamp(exe)
    if not stamp or not stamp.get("native_sha256"):
        return True, "missing_stamp"
    expected = native_build_signature(native_dir)
    if str(stamp.get("native_sha256")) != expected:
        return True, "hash_mismatch"
    return False, "ok"

REPLACEMENTS = (
    "game_state.o",
    "game_settings.o",
    "gfx_present.o",
    "ov_hid.o",
    "ov_system.o",
    "romfs.o",
    "p4ap_bridge.o",
    "p4ap_boot.o",
)


def default_native_dir() -> Path:
    bundle = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    return bundle / "native"


def _copy_if_changed(source: Path, destination: Path) -> None:
    if not destination.exists() or not filecmp.cmp(source, destination, shallow=False):
        shutil.copyfile(source, destination)


def _replace_once(text: str, before: str, after: str, label: str) -> str:
    count = text.count(before)
    if count != 1:
        raise RuntimeError(f"Unexpected Pluckomp source in {label} (matched {count}x): {before[:60]!r}")
    return text.replace(before, after, 1)


def _patch_game_state(original: str) -> str:
    text = _replace_once(original, '#include "host.h"', '#include "host.h"\n#include "p4ap_boot.h"', "game_state.c")
    anchor = "    uint32_t s = *(const uint32_t *)(uintptr_t)(c->x[0] + SEQ_STATE);\n"
    text = _replace_once(
        text,
        anchor,
        anchor + "    p4ap_observe_boot(s);\n    p4ap_update_title_menu(c);\n",
        "game_state.c",
    )
    dbg = "    debug_install();"
    if text.count(dbg) != 1:
        raise RuntimeError("Unexpected Pluckomp adapter hook point in game_state.c")
    pos = text.index("\n", text.index(dbg)) + 1
    return text[:pos] + "    p4ap_install_game_adapter();\n" + text[pos:]


def _patch_gfx_present(original: str) -> str:
    text = _replace_once(original, '#include "fps_overlay.h"', '#include "fps_overlay.h"\n#include "p4ap_boot.h"', "gfx_present.c")
    text = _replace_once(
        text,
        "PANEL_MENU, PANEL_FPS, PANEL_OSK, PANELS",
        "PANEL_MENU, PANEL_FPS, PANEL_OSK, PANEL_P4AP, PANEL_P4AP_ICON, PANEL_P4AP_TOAST, PANELS",
        "gfx_present.c",
    )
    return _replace_once(
        text,
        "    if (fps_overlay_layout(sw, sh, &x, &y, &mw, &mh)",
        "    if (p4ap_title_layout(sw, sh, &x, &y, &mw, &mh) &&\n"
        "        stage_panel(PANEL_P4AP, slot, p4ap_title_paint, mw, mh, bgra))\n"
        "        blend_panel(cb, dst, PANEL_P4AP, slot, x, y, mw, mh, 1);\n"
        "    if (p4ap_icon_layout(sw, sh, &x, &y, &mw, &mh) &&\n"
        "        stage_panel(PANEL_P4AP_ICON, slot, p4ap_icon_paint, mw, mh, bgra))\n"
        "        blend_panel(cb, dst, PANEL_P4AP_ICON, slot, x, y, mw, mh, 1);\n"
        "    if (p4ap_toast_layout(sw, sh, &x, &y, &mw, &mh) &&\n"
        "        stage_panel(PANEL_P4AP_TOAST, slot, p4ap_toast_paint, mw, mh, bgra))\n"
        "        blend_panel(cb, dst, PANEL_P4AP_TOAST, slot, x, y, mw, mh, 1);\n"
        "    if (fps_overlay_layout(sw, sh, &x, &y, &mw, &mh)",
        "gfx_present.c",
    )


def _patch_ov_hid(original: str) -> str:
    text = _replace_once(original, '#include "input.h"', '#include "input.h"\n#include "p4ap_boot.h"', "ov_hid.c")
    anchor = "        input_poll(&in);"
    return _replace_once(
        text,
        anchor,
        anchor + "\n        p4ap_title_filter(&in.buttons, &in.lx, &in.ly);",
        "ov_hid.c",
    )


def _patch_ov_system(original: str) -> str:
    anchor = '        memset(out, 0, 33);\n        memcpy(out, "Local", 5);'
    replacement = (
        "        memset(out, 0, 33);\n"
        '        const char *nick = getenv("P4AP_SLOT_NAME");\n'
        "        if (nick && *nick) {\n"
        "            size_t len = strlen(nick);\n"
        "            if (len > 32) len = 32;\n"
        "            memcpy(out, nick, len);\n"
        "        } else {\n"
        '            memcpy(out, "Local", 5);\n'
        "        }"
    )
    return _replace_once(original, anchor, replacement, "ov_system.c")


def _patch_romfs(original: str) -> str:
    text = original
    if "mods_file(" in text:
        # Pluckomp 0.4.2 / 0.4.3 romfs.c (with mods.c overlay).
        for before, after in (
            ("static void init_root", '#include "p4ap_maps.h"\n\nstatic void init_root'),
            ('rt_log("RomFS: %s", root);', 'rt_log("RomFS: %s", root);\n    ap_maps_init();'),
            (
                "static int file_path(const char *rel, char *out, size_t n) {",
                "static int file_path(const char *rel, char *out, size_t n) {\n"
                '    if (ap_tail && ap_same_path(rel, P4AP_CONTAINER ".utoc"))\n'
                '        return snprintf(out, n, "%s", ap_index) < (int)n && plat_file_exists(out);',
            ),
            (
                "            handles[i] = f;",
                "            handles[i] = f;\n"
                "            ap_split[i] = 0;\n"
                '            if (ap_tail && ap_same_path(rel, P4AP_CONTAINER ".ucas")) {\n'
                "                ap_split[i] = 1;\n"
                "                size = ap_base_size + ap_tail_size;\n"
                '            } else if (ap_pak_tail && ap_same_path(rel, P4AP_CONTAINER ".pak")) {\n'
                "                ap_split[i] = 2;\n"
                "                size = ap_pak_base_size + ap_pak_tail_size;\n"
                "            }",
            ),
            ("plat_file_pread(handles[j],", "ap_maps_read(j,"),
        ):
            text = _replace_once(text, before, after, "romfs.c (0.4.3)")
        return text
    for before, after in (
        ("static void init_root", '#include "p4ap_maps.h"\n\nstatic void init_root'),
        ('rt_log("RomFS: %s", root);', 'rt_log("RomFS: %s", root);\n    ap_maps_init();'),
        (
            '    return snprintf(out, n, "%s%s%s"',
            '    if (ap_tail && ap_same_path(p, P4AP_CONTAINER ".utoc"))\n'
            '        return snprintf(out, n, "%s", ap_index) < (int)n;\n'
            '    return snprintf(out, n, "%s%s%s"',
        ),
        (
            "            handles[i] = f;",
            "            handles[i] = f;\n"
            "            ap_split[i] = 0;\n"
            '            if (ap_tail && ap_same_path(p + strlen(root) + 1, P4AP_CONTAINER ".ucas")) {\n'
            "                ap_split[i] = 1;\n"
            "                size = ap_base_size + ap_tail_size;\n"
            '            } else if (ap_pak_tail && ap_same_path(p + strlen(root) + 1, P4AP_CONTAINER ".pak")) {\n'
            "                ap_split[i] = 2;\n"
            "                size = ap_pak_base_size + ap_pak_tail_size;\n"
            "            }",
        ),
        ("plat_file_pread(handles[j],", "ap_maps_read(j,"),
    ):
        text = _replace_once(text, before, after, "romfs.c")
    return text


def _run_cmd(cmd: list[str], log, creationflags: int = 0) -> None:
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=creationflags,
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        log(line)
    code = proc.wait()
    if code != 0:
        raise RuntimeError(f"Command failed (code {code}): {Path(cmd[0]).name}")


def build_pluckomp_ap(
    install_dir: Path,
    output_root: Path,
    output_name: str = "pluckomp-ap.exe",
    native_dir: Path | None = None,
    log=None,
) -> Path:
    """Build an isolated pluckomp-ap executable from an existing Pluckomp 0.4.0–0.4.3 install (Pikmin 4 v2.0.0 or v2.0.1)."""
    if log is None:
        log = lambda msg: print(msg, end="", flush=True)
    if Path(output_name).name != output_name or not output_name.endswith(".exe"):
        raise RuntimeError(f"Expected an executable filename, got: {output_name}")

    install = Path(install_dir).resolve()
    version_file = install / "current.txt"
    if not version_file.is_file():
        raise RuntimeError(
            f"No current.txt found in {install}. Select your Pluckomp root folder after installing Pikmin 4 v2.0.0 or v2.0.1."
        )
    version = version_file.read_text(encoding="utf-8").strip()
    if version not in SUPPORTED_PLUCKOMP:
        raise RuntimeError(
            f"Supported Pluckomp versions: {', '.join(SUPPORTED_PLUCKOMP)} (found '{version}')."
        )

    game_ver = ""
    for rel in ("game/game-version.txt", "work/game-version.txt"):
        p = install / rel
        if p.is_file():
            game_ver = p.read_text(encoding="utf-8").strip()
            break
    if not game_ver:
        for gv in ("393216", "327680"):
            if (install / "work" / "build" / f"0100B7C00933A800-v{gv}").is_dir():
                game_ver = gv
                break
    if game_ver not in SUPPORTED_GAME_VERSIONS:
        raise RuntimeError(
            f"Supported Pikmin 4 builds: v2.0.0 (327680) and v2.0.1 (393216); found '{game_ver or 'unknown'}'."
        )
    game_label, ver_tag, extra_defs = SUPPORTED_GAME_VERSIONS[game_ver]
    log(f"[Pluckomp AP] Pluckomp {version} / Pikmin 4 v{game_ver} ({game_label})\n")

    installed_src = install / "work" / "src" / "runtime"
    original_obj = install / "work" / "build" / ver_tag / "obj"
    generated = install / "work" / "generated" / ver_tag
    if not installed_src.is_dir():
        raise RuntimeError(f"Missing Pluckomp runtime sources at {installed_src}. Finish setting up Pikmin 4 {game_label} in Pluckomp first.")
    if not original_obj.is_dir() or not (original_obj / "runtime" / "game_state.o").is_file():
        raise RuntimeError(f"Missing Pluckomp build objects at {original_obj}. Finish building Pikmin 4 {game_label} in Pluckomp first.")
    if not generated.is_dir():
        raise RuntimeError(f"Missing Pluckomp generated headers at {generated}.")

    toolchains = list((install / "toolchain").glob("*/bin/clang.exe"))
    if len(toolchains) != 1:
        raise RuntimeError(f"Expected one installed Pluckomp toolchain in {install / 'toolchain'}, found {len(toolchains)}.")
    compiler = toolchains[0]
    toolchain = compiler.parent.parent

    nat = Path(native_dir) if native_dir is not None else default_native_dir()
    missing = [name for name in NATIVE_FILES if not (nat / name).is_file()]
    if missing:
        raise RuntimeError(f"Missing bundled native bridge files: {', '.join(missing)}")

    out_root = Path(output_root).resolve()
    staged_rt = out_root / "build" / "pluckomp-ap-runtime"
    staged_rt.mkdir(parents=True, exist_ok=True)
    log("[Pluckomp AP] Staging native bridge and patched runtime files...\n")
    for name in NATIVE_FILES:
        _copy_if_changed(nat / name, staged_rt / name)

    patchers = {
        "game_state.c": _patch_game_state,
        "game_settings.c": lambda s: s,
        "gfx_present.c": _patch_gfx_present,
        "ov_hid.c": _patch_ov_hid,
        "ov_system.c": _patch_ov_system,
        "romfs.c": _patch_romfs,
    }
    for fname, fn in patchers.items():
        src_path = installed_src / fname
        if not src_path.is_file():
            raise RuntimeError(f"Missing Pluckomp runtime file: {src_path}")
        raw = src_path.read_text(encoding="utf-8")
        patched = fn(raw)
        dst_path = staged_rt / fname
        dst_path.write_text(patched, encoding="utf-8", newline="\n")

    excluded = {
        original_obj / "runtime" / name
        for name in ("game_state.o", "game_settings.o", "gfx_present.o", "ov_hid.o", "ov_system.o", "romfs.o")
    }
    objects = [p for p in original_obj.rglob("*.o") if p not in excluded]
    if not objects:
        raise RuntimeError(f"No Pluckomp object files found in {original_obj}.")

    build_dir = out_root / "build" / "pluckomp-ap-test"
    obj_dir = build_dir / "obj" / "runtime"
    obj_dir.mkdir(parents=True, exist_ok=True)

    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    for obj_name in REPLACEMENTS:
        source = staged_rt / Path(obj_name).with_suffix(".c")
        target = obj_dir / obj_name
        log(f"[Pluckomp AP] Compiling {source.name}...\n")
        _run_cmd(
            [
                str(compiler), "-O3", "-DNDEBUG", "-Wall", "-Wno-unused-function",
                "-fno-strict-aliasing", "-march=x86-64-v3", "-std=gnu11",
                "-D_WIN32_WINNT=0x0A00",
                *extra_defs,
                "-idirafter", str(toolchain / "include"),
                "-idirafter", str(toolchain / "include" / "vma"),
                "-I", str(staged_rt),
                "-I", str(installed_src),
                "-I", str(generated),
                "-c", str(source),
                "-o", str(target),
            ],
            log,
            creationflags=creationflags,
        )
        objects.append(target)

    response = build_dir / "objects.rsp"
    response.write_text("\n".join(f'"{p.as_posix()}"' for p in objects), encoding="utf-8")
    libs = [
        "-lbcrypt", "-lsynchronization", "-lntdll", "-lwinmm", "-lvulkan-1", "-lSDL3",
        "-luser32", "-lgdi32", "-lshell32", "-lole32", "-l:libvpx.a", "-l:libz.a",
        "-l:libopus.a", "-l:libwinpthread.a", "-Wl,-Bstatic", "-lc++", "-Wl,-Bdynamic",
    ]
    temp_exe = build_dir / "pluckomp-building.exe"
    final_exe = build_dir / output_name
    log(f"[Pluckomp AP] Linking {output_name}...\n")
    _run_cmd(
        [
            str(compiler), "-fuse-ld=lld", "-Wl,--stack,8388608",
            "-L", str(toolchain / "lib"),
            f"@{response}", *libs, "-o", str(temp_exe),
        ],
        log,
        creationflags=creationflags,
    )
    temp_exe.replace(final_exe)

    try:
        from tools.ap_patch import expected_world_version
        world_ver = expected_world_version()
    except Exception:
        world_ver = ""
    stamp = {
        "native_sha256": native_build_signature(nat),
        "world_version": world_ver,
        "game_version": game_ver,
        "pluckomp_version": version,
    }
    (build_dir / STAMP_NAME).write_text(json.dumps(stamp, indent=2) + "\n", encoding="utf-8")

    for dll in ("SDL3.dll", "libiconv-2.dll"):
        _copy_if_changed(toolchain / "bin" / dll, build_dir / dll)
    for extra in ("pluckomp_xlate.exe", "pluckomp_xlate.id"):
        src = install / "game" / extra
        if not src.is_file():
            raise RuntimeError(f"Missing Pluckomp shader translator file: {src}")
        _copy_if_changed(src, build_dir / extra)
    cache = install / "game" / "shader-cache"
    if cache.is_dir():
        shutil.copytree(
            cache,
            build_dir / "shader-cache",
            dirs_exist_ok=True,
            copy_function=lambda src, dst: dst if Path(dst).exists() else shutil.copy2(src, dst),
        )
    return final_exe
