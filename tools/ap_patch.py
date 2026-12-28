"""Build local Pluckomp patches (mission.pak + optional maps.utoc/maps.ucas) from a .appikmin4 file.

Equivalent to `ootrr ap-build <file>.apootrr <romfs> <mods>`. The original RomFS
is always read-only; generated patches live strictly inside the output folder.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[1]
)
BUNDLE_ROOT = Path(getattr(sys, "_MEIPASS", ROOT))
if str(ROOT / "client") not in sys.path:
    sys.path.insert(0, str(ROOT / "client"))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from bridge import goal_message
try:
    from tools.build_pak_patch import build_mission_pak
except ImportError:
    from build_pak_patch import build_mission_pak

SCHEMA_VERSION = 1


def expected_world_version() -> str:
    manifest = json.loads((BUNDLE_ROOT / "worlds" / "pikmin4" / "archipelago.json").read_text(encoding="utf-8"))
    return str(manifest.get("world_version", ""))


def load_appikmin4(path: Path, check_version: bool = True) -> dict:
    """Read and validate a .appikmin4 patch file (AP ZIP container or plain JSON)."""
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path, "r") as zf:
            names = set(zf.namelist())
            if "patch.json" not in names:
                raise ValueError("El archivo .appikmin4 ZIP no contiene patch.json.")
            data = json.loads(zf.read("patch.json").decode("utf-8"))
            if "archipelago.json" in names:
                manifest = json.loads(zf.read("archipelago.json").decode("utf-8"))
                if manifest.get("server") and not data.get("server"):
                    data["server"] = manifest["server"]
                if manifest.get("player_name") and not data.get("slot_name"):
                    data["slot_name"] = manifest["player_name"]
    else:
        data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("El archivo .appikmin4 no es un objeto JSON válido.")
    if data.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"Versión de esquema no soportada: {data.get('schema_version')!r}")
    if data.get("game") != "Pikmin 4":
        raise ValueError(f"Juego inesperado en .appikmin4: {data.get('game')!r}")
    expected = expected_world_version()
    actual = str(data.get("world_version", ""))
    if check_version and expected and actual != expected:
        raise ValueError(
            f"Versión de mundo incompatible: el archivo usa {actual!r} y este lanzador usa {expected!r}."
        )
    if not isinstance(data.get("goal"), dict):
        raise ValueError("Falta el campo 'goal' en .appikmin4.")
    if not data.get("seed"):
        raise ValueError("Falta el campo 'seed' en .appikmin4.")
    if not isinstance(data.get("locations", []), list):
        raise ValueError("El campo 'locations' debe ser una lista.")
    return data


def build_from_appikmin4(
    patch_file: Path,
    romfs: Path,
    output_dir: Path,
    include_maps: bool = True,
    check_version: bool = True,
) -> dict:
    """Generate mission.pak (and maps.utoc/maps.ucas when configured) from .appikmin4."""
    data = load_appikmin4(patch_file, check_version=check_version)
    output_dir.mkdir(parents=True, exist_ok=True)
    goal_text = goal_message(data["goal"], lang=os.environ.get("P4AP_LANG", "en"))
    pak_path = build_mission_pak(romfs, output_dir, goal_text)

    maps_built = False
    maps_skipped_reason = None
    preset = data.get("dandori_preset")
    editor_dir = ROOT / "build" / "p4asset-work" / "P4UassetEditor"
    if include_maps and isinstance(preset, dict):
        if not editor_dir.is_dir():
            maps_skipped_reason = (
                "Falta build/p4asset-work/P4UassetEditor (necesario para generar maps.utoc/maps.ucas). "
                "Se generó mission.pak igualmente."
            )
            print(f"[.appikmin4] Aviso: {maps_skipped_reason}", flush=True)
        elif not shutil.which("node"):
            maps_skipped_reason = (
                "No se encontró Node.js en PATH (necesario para generar maps.utoc/maps.ucas). "
                "Se generó mission.pak igualmente."
            )
            print(f"[.appikmin4] Aviso: {maps_skipped_reason}", flush=True)
        else:
            venv = Path(os.environ["VIRTUAL_ENV"]) if os.environ.get("VIRTUAL_ENV") else None
            map_python = next(
                (p for p in (
                    *((venv / "Scripts" / "python.exe", venv / "bin" / "python") if venv else ()),
                    ROOT / "build" / "launcher-venv" / "Scripts" / "python.exe",
                    ROOT / "build" / "launcher-venv" / "bin" / "python",
                ) if p.is_file()),
                None,
            )
            if map_python is None:
                if getattr(sys, "frozen", False):
                    found_py = shutil.which("python3") or shutil.which("python")
                    map_python = Path(found_py) if found_py else None
                else:
                    map_python = Path(sys.executable)
            seed_maps_script = ROOT / "tools" / "build_seed_maps.py"
            if map_python is None or not seed_maps_script.is_file():
                maps_skipped_reason = (
                    "No se encontró Python/build_seed_maps.py (necesario para generar maps.utoc/maps.ucas). "
                    "Se generó mission.pak igualmente."
                )
                print(f"[.appikmin4] Aviso: {maps_skipped_reason}", flush=True)
            else:
                with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".json", delete=False) as tmp:
                    preset_path = Path(tmp.name)
                    json.dump(preset, tmp)
                try:
                    subprocess.run(
                        [str(map_python), str(seed_maps_script),
                         "--romfs", str(romfs),
                         "--preset", str(preset_path),
                         "--seed", str(data["seed"]),
                         "--output", str(output_dir)],
                        cwd=ROOT, check=True,
                    )
                    maps_built = (output_dir / "maps.utoc").is_file() and (output_dir / "maps.ucas").is_file()
                finally:
                    preset_path.unlink(missing_ok=True)

    summary = {
        "schema_version": SCHEMA_VERSION,
        "world_version": data.get("world_version"),
        "seed": data.get("seed"),
        "server": data.get("server"),
        "slot_name": data.get("slot_name"),
        "goal_text": goal_text,
        "locations_count": len(data.get("locations", [])),
        "mission_pak": str(pak_path),
        "maps_built": maps_built,
        **({"maps_skipped_reason": maps_skipped_reason} if maps_skipped_reason else {}),
    }
    (output_dir / "patch-manifest.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("patch_file", type=Path, help="Path to the player's .appikmin4 file")
    parser.add_argument("--romfs", type=Path, required=True, help="Local Pikmin 4 v2.0.0 RomFS directory (read-only)")
    parser.add_argument("--output", type=Path, required=True, help="Output folder for mission.pak / maps.*")
    parser.add_argument("--no-maps", action="store_true", help="Build only mission.pak (skip Dandori map generation)")
    parser.add_argument("--ignore-version", action="store_true", help="Allow building even if world_version differs")
    args = parser.parse_args()
    summary = build_from_appikmin4(
        args.patch_file,
        args.romfs,
        args.output,
        include_maps=not args.no_maps,
        check_version=not args.ignore_version,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
