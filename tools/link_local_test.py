"""Link an isolated Windows test build using an existing Pluckomp 0.4.0 build.

First install the bridge with tools/install_native_bridge.py.
The installed objects are read only. The result includes game code and is for
personal use only.
"""

import argparse
import hashlib
import filecmp
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build" / "pluckomp-ap-test"


def copy_if_changed(source: Path, destination: Path) -> None:
    # A running test instance may have these shared files open.
    if not destination.exists() or not filecmp.cmp(source, destination, shallow=False):
        shutil.copyfile(source, destination)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", type=Path, required=True)
    parser.add_argument("--output-name", default="pluckomp.exe")
    args = parser.parse_args()
    if Path(args.output_name).name != args.output_name or not args.output_name.endswith(".exe"):
        raise SystemExit("Expected an executable filename")
    install = args.install.resolve()
    if (install / "current.txt").read_text().strip() != "0.4.0":
        raise SystemExit("Expected Pluckomp 0.4.0")
    installed_src = install / "work" / "src" / "runtime"
    local_src = ROOT / "external" / "Pluckomp" / "runtime"
    for path in local_src.rglob("*"):
        if path.suffix not in {".c", ".cpp"} or path.name in {"game_state.c", "game_settings.c", "gfx_present.c", "ov_hid.c", "ov_system.c", "romfs.c", "p4ap_bridge.c", "p4ap_boot.c"}:
            continue
        other = installed_src / path.relative_to(local_src)
        if not other.exists() or hashlib.sha256(path.read_bytes()).digest() != hashlib.sha256(other.read_bytes()).digest():
            raise SystemExit(f"Runtime source differs from installed build: {path.relative_to(local_src)}")
    original = install / "work" / "build" / "0100B7C00933A800-v327680" / "obj"
    replacements = ("game_state.o", "game_settings.o", "gfx_present.o", "ov_hid.o", "ov_system.o", "romfs.o", "p4ap_bridge.o", "p4ap_boot.o")
    objects = [p for p in original.rglob("*.o") if p not in
               (original / "runtime" / "game_state.o", original / "runtime" / "game_settings.o",
                original / "runtime" / "gfx_present.o", original / "runtime" / "ov_hid.o",
                original / "runtime" / "ov_system.o", original / "runtime" / "romfs.o")]
    if not objects or not (original / "runtime" / "game_state.o").exists():
        raise SystemExit("Installed object files not found")
    toolchains = list((install / "toolchain").glob("*/bin/clang.exe"))
    if len(toolchains) != 1:
        raise SystemExit("Expected one installed toolchain")
    compiler = toolchains[0]
    toolchain = compiler.parent.parent
    BUILD.mkdir(parents=True, exist_ok=True)
    object_dir = BUILD / "obj" / "runtime"
    object_dir.mkdir(parents=True, exist_ok=True)
    generated = install / "work" / "generated" / "0100B7C00933A800-v327680"
    for name in replacements:
        source = local_src / Path(name).with_suffix(".c")
        target = object_dir / name
        subprocess.run([str(compiler), "-O3", "-DNDEBUG", "-Wall", "-Wno-unused-function",
                        "-fno-strict-aliasing", "-march=x86-64-v3", "-std=gnu11",
                        "-D_WIN32_WINNT=0x0A00", "-idirafter", str(toolchain / "include"),
                        "-idirafter", str(toolchain / "include" / "vma"),
                        "-I", str(local_src), "-I", str(generated),
                        "-c", str(source), "-o", str(target)], check=True)
        objects.append(target)
    response = BUILD / "objects.rsp"
    response.write_text("\n".join(f'"{p.as_posix()}"' for p in objects), encoding="utf-8")
    libs = ["-lbcrypt", "-lsynchronization", "-lntdll", "-lwinmm", "-lvulkan-1", "-lSDL3",
            "-luser32", "-lgdi32", "-lshell32", "-lole32", "-l:libvpx.a", "-l:libz.a",
            "-l:libopus.a", "-l:libwinpthread.a", "-Wl,-Bstatic", "-lc++", "-Wl,-Bdynamic"]
    output = BUILD / "pluckomp-building.exe"
    subprocess.run([str(compiler), "-fuse-ld=lld", "-Wl,--stack,8388608", "-L", str(toolchain / "lib"),
                    f"@{response}", *libs, "-o", str(output)], check=True)
    output.replace(BUILD / args.output_name)
    for name in ("SDL3.dll", "libiconv-2.dll"):
        copy_if_changed(toolchain / "bin" / name, BUILD / name)
    # The packaged game keeps the shader translator beside its executable.
    for name in ("pluckomp_xlate.exe", "pluckomp_xlate.id"):
        source = install / "game" / name
        if not source.is_file():
            raise SystemExit(f"Missing Pluckomp shader translator file: {source}")
        copy_if_changed(source, BUILD / name)
    cache = install / "game" / "shader-cache"
    if cache.is_dir():
        shutil.copytree(cache, BUILD / "shader-cache", dirs_exist_ok=True,
                        copy_function=lambda src, dst: dst if Path(dst).exists() else shutil.copy2(src, dst))
    print(BUILD / args.output_name)


if __name__ == "__main__":
    main()
