"""Build the Windows launcher using PyInstaller in the active Python environment."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
STAGING = ROOT / "build/launcher-staging"
NAME = "Pikmin 4 Launcher.exe"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage-only", action="store_true")
    args = parser.parse_args()
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
           "--onefile", "--windowed", "--name", Path(NAME).stem,
           "--icon", str(ROOT / "assets/launcher.ico"),
           "--add-data", f"{ROOT / 'assets'};assets"]
    for name in ("treasures.json", "treasure_candidates.json", "story_catalog.json",
                 "exploration_catalog.json", "world_checks.json",
                 "real_treasures.json", "real_castaways.json", "data.py", "archipelago.json"):
        cmd.extend(["--add-data", f"{ROOT / 'worlds/pikmin4' / name};worlds/pikmin4"])
    for name in ("bridge.py", "standalone_client.py"):
        cmd.extend(["--add-data", f"{ROOT / 'client' / name};client"])
    for name in ("p4ap_bridge.c", "p4ap_bridge.h", "p4ap_boot.c", "p4ap_boot.h",
                 "p4ap_area.h", "p4ap_offsets.h", "p4ap_title_sprite.h", "p4ap_logo_icon.h",
                 "p4ap_title_menu.inc", "p4ap_maps.h"):
        cmd.extend(["--add-data", f"{ROOT / 'native' / name};native"])
    cmd.extend(["--hidden-import", "standalone_client",
                "--hidden-import", "bridge",
                "--hidden-import", "tools.build_pak_patch",
                "--hidden-import", "tools.build_pluckomp_ap",
                "--hidden-import", "tools.ap_patch",
                "--hidden-import", "tools.build_seed_maps",
                "--hidden-import", "tools.p4_cityhash",
                "--hidden-import", "tools.p4_uasset",
                "--hidden-import", "tools.p4_iostore",
                "--hidden-import", "tools.p4_maps",
                "--hidden-import", "tools.p4_dandori_seed",
                "--hidden-import", "tools.tutorial_skip",
                "--hidden-import", "tools.button_prompts",
                "--hidden-import", "tools.dandori_preset",
                "--hidden-import", "tools.dandori_rules",
                "--hidden-import", "tools.radar_maps",
                "--hidden-import", "tools.map_icons",
                "--hidden-import", "tools.update_check",
                "--collect-submodules", "websockets",
                "--paths", str(ROOT), "--paths", str(ROOT / "client"),
                "--distpath", str(STAGING),
                "--workpath", str(ROOT / "build/pyinstaller/work"),
                "--specpath", str(ROOT / "build/pyinstaller"),
                str(ROOT / "Start Pikmin AP.pyw")])
    subprocess.run(cmd, cwd=ROOT, check=True)
    if not args.stage_only:
        try:
            os.replace(STAGING / NAME, ROOT / NAME)
        except PermissionError:
            backup = ROOT / "build/launcher-archive" / f"previous-{uuid4().hex}.exe"
            backup.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.rename(ROOT / NAME, backup)
            except OSError as exc:
                raise SystemExit("El EXE está en uso. Cierra el lanzador para instalar la copia de build/launcher-staging.") from exc
            try:
                os.replace(STAGING / NAME, ROOT / NAME)
            except OSError:
                os.rename(backup, ROOT / NAME)
                raise


if __name__ == "__main__":
    main()
