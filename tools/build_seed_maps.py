"""Build deterministic per-seed IoStore map patches (maps.utoc + maps.ucas).

Reads the original RomFS strictly read-only, runs the headless DandoriDesktop
randomiser (tools/seed_maps.cjs) on cached decoded JSONs (build/map-sources),
re-encodes only modified .uasset files, and writes a split tail patch that
runtime/romfs.c (native/p4ap_maps.h) mounts via P4AP_MAP_DIR.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from dandori_preset import DEFAULTS, validate
from dandori_rules import prepare_settings, runner_settings
from p4_iostore import Store
from p4_maps import Codec, prepare_inputs
from tutorial_skip import build_tutorial_skip_changes
from button_prompts import ASSET_PATH as BUTTON_ATLAS_PATH, VALID_STYLES as BUTTON_STYLES, build_button_atlas_uasset

DEFAULT_MAPS = (
    "Area001", "Area002", "Area003", "Area004", "Area006", "Area010",
    "Area500", "Night001", "Night002",
)


def _preset_signature(romfs: Path, seed: str, settings: dict | None, button_style: str) -> str:
    payload = {
        "v": 3,
        "romfs": str(romfs.resolve()),
        "seed": seed,
        "settings": settings,
        "skip_tutorials": True,
        "button_style": button_style,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def _source_cache(store: Store) -> Path:
    key = hashlib.sha256(f"{store.size}:{store.blocks}:{store.n}".encode()).hexdigest()[:16]
    return ROOT / "build" / "map-sources" / key


def _node_exe() -> str:
    node = shutil.which("node")
    if not node:
        raise RuntimeError("Node.js is required to generate randomized seed maps.")
    return node


def _normalize_settings(preset_data: dict) -> dict:
    clean = runner_settings(prepare_settings(validate(preset_data), DEFAULTS))
    defaults = {
        "weights": {},
        "creaturesLfL": True,
        "treasuresLfL": True,
        "randPileAmounts": False,
        "retainMaterials": True,
    }
    return defaults | clean


def build_seed_maps(
    romfs: Path,
    preset_path: Path | None,
    seed: str,
    output_dir: Path,
    areas: list[str] | None = None,
    button_style: str = "nintendo",
) -> Path | None:
    """Generate (or reuse cached) maps.utoc + maps.ucas for a seed, preset, and button style."""
    button_style = (button_style or "nintendo").strip().lower()
    if button_style not in BUTTON_STYLES:
        raise ValueError(f"Estilo de botones no soportado: {button_style!r}")

    settings: dict | None = None
    if preset_path is not None:
        preset_data = json.loads(preset_path.read_text(encoding="utf-8"))
        settings = _normalize_settings(preset_data)
        if areas:
            settings["maps"] = areas

    sig = _preset_signature(romfs, seed, settings, button_style)
    manifest_path = output_dir / "manifest.json"
    if (
        manifest_path.is_file()
        and (output_dir / "maps.utoc").is_file()
        and (output_dir / "maps.ucas").is_file()
    ):
        try:
            existing = json.loads(manifest_path.read_text(encoding="utf-8"))
            if existing.get("signature") == sig:
                print(f"Reusing cached seed maps in {output_dir}", flush=True)
                return output_dir
        except (OSError, ValueError):
            pass

    store = Store(romfs)
    cache = _source_cache(store)
    codec = Codec(store)
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="p4ap-maps-", dir=ROOT / "build") as tmp:
        tmp_path = Path(tmp)
        changes: list[tuple[str, bytes]] = []

        if settings is not None:
            prepare_inputs(store, codec, cache)
            if "maps" not in settings:
                maps = []
                area_dir = cache / "Maps" / "Main" / "Area"
                if area_dir.is_dir():
                    for p in sorted(area_dir.iterdir()):
                        if p.is_dir() and p.name != "Area011":
                            maps.append(p.name)
                cave_dir = cache / "Maps" / "Madori" / "Cave"
                if cave_dir.is_dir():
                    for p in sorted(cave_dir.iterdir()):
                        if p.is_dir():
                            for floor in sorted(p.iterdir()):
                                if floor.is_dir():
                                    maps.append(floor.name)
                settings["maps"] = maps

            node = _node_exe()
            json_out = tmp_path / "out"
            json_out.mkdir()
            job_path = tmp_path / "job.json"
            job_path.write_text(
                json.dumps({
                    "source": str(cache),
                    "output": str(json_out),
                    "seed": seed,
                    "settings": settings,
                }),
                encoding="utf-8",
            )
            print(f"Generating randomized maps for seed {seed}…", flush=True)
            subprocess.run(
                [node, str(ROOT / "tools" / "seed_maps.cjs"), str(job_path)],
                cwd=ROOT,
                check=True,
            )

            # Re-encode only the JSON files that Dandori actually changed.
            for path in sorted(json_out.rglob("*.json")):
                rel = path.relative_to(json_out).as_posix()
                uasset_rel = rel[:-5] + ".uasset"
                if uasset_rel not in store.files:
                    continue
                modified = json.loads(path.read_text(encoding="utf-8"))
                orig = json.loads((cache / rel).read_text(encoding="utf-8"))
                if "Extra" in modified and "Content" in modified:
                    reduced = modified
                elif isinstance(modified, list):
                    orig["Content"][0]["ActorGeneratorList"] = modified
                    reduced = orig
                elif isinstance(modified, dict) and len(orig.get("Content", [])) > 1 and "Rows" in orig["Content"][1]:
                    orig["Content"][1]["Rows"] = modified
                    reduced = orig
                else:
                    raise ValueError(f"Formato modificado inesperado para {rel}")
                encoded = codec.encode(uasset_rel, reduced)
                changes.append((uasset_rel, encoded))

        tutorial_changes = build_tutorial_skip_changes(store, codec)
        if tutorial_changes:
            print(f"Applying tutorial/demo skip patches ({len(tutorial_changes)} table(s))…", flush=True)
            changes.extend(tutorial_changes)

        if button_style != "nintendo" and BUTTON_ATLAS_PATH in store.files:
            print(f"Generating {button_style.upper()} button prompts…", flush=True)
            raw_atlas = store.read(store.files[BUTTON_ATLAS_PATH])
            patched_atlas, _ = build_button_atlas_uasset(raw_atlas, button_style)
            changes.append((BUTTON_ATLAS_PATH, patched_atlas))

        if not changes:
            print("No map changes produced for this preset.", flush=True)
            return None

        tmp_patch = tmp_path / "patch"
        tmp_patch.mkdir()
        print(f"Encoding {len(changes)} changed asset(s) into IoStore tail patch…", flush=True)
        store.write_patch(tmp_patch, changes)

        for name in ("maps.utoc", "maps.ucas"):
            (tmp_patch / name).replace(output_dir / name)
        manifest_path.write_text(
            json.dumps({
                "signature": sig,
                "seed": seed,
                "button_style": button_style,
                "changed_assets": [p for p, _ in changes],
            }, indent=2),
            encoding="utf-8",
        )
    print(f"Seed maps ready: {output_dir} ({len(changes)} assets)", flush=True)
    return output_dir


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--romfs", type=Path, required=True)
    parser.add_argument("--preset", type=Path, help="Optional Dandori preset JSON")
    parser.add_argument("--seed", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--button-style", default="nintendo", choices=BUTTON_STYLES)
    parser.add_argument("--maps", nargs="*", help="Optional subset of map names (e.g. Area001 Cave001_F00)")
    args = parser.parse_args()
    build_seed_maps(args.romfs, args.preset, args.seed, args.output, args.maps, args.button_style)


if __name__ == "__main__":
    main()
