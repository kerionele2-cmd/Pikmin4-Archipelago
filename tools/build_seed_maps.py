"""Build deterministic per-seed IoStore map patches (maps.utoc + maps.ucas).

100% pure Python — reads the original RomFS strictly read-only, runs the
built-in Dandori-compatible patcher (tools/p4_dandori_seed.py), tutorial/demo
skipper (tools/tutorial_skip.py), and optional controller button prompt patcher
(tools/button_prompts.py), and writes a split tail patch that runtime/romfs.c
(native/p4ap_maps.h) mounts via P4AP_MAP_DIR.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

ROOT = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[1]
)
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

try:
    from tools.dandori_preset import DEFAULTS, validate
    from tools.dandori_rules import prepare_settings, runner_settings
    from tools.p4_iostore import Store
    from tools.p4_maps import Codec
    from tools.p4_dandori_seed import build_pure_dandori_changes
    from tools.tutorial_skip import build_tutorial_skip_changes
except ImportError:
    from dandori_preset import DEFAULTS, validate
    from dandori_rules import prepare_settings, runner_settings
    from p4_iostore import Store
    from p4_maps import Codec
    from p4_dandori_seed import build_pure_dandori_changes
    from tutorial_skip import build_tutorial_skip_changes

BUTTON_STYLES = ("nintendo", "ps5", "ps4", "xbox")


def _preset_signature(romfs: Path, seed: str, settings: dict | None, button_style: str) -> str:
    payload = {
        "v": 17,
        "engine": "pure-python",
        "romfs": str(romfs.resolve()),
        "seed": seed,
        "settings": settings,
        "skip_tutorials": True,
        "button_style": button_style,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def _normalize_settings(preset_data: dict) -> dict:
    return runner_settings(prepare_settings(validate(preset_data), DEFAULTS))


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
        raise ValueError(f"Unsupported button style: {button_style!r}")

    settings: dict | None = None
    if preset_path is not None:
        preset_data = json.loads(preset_path.read_text(encoding="utf-8"))
        settings = _normalize_settings(preset_data)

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
    codec = Codec(store)
    output_dir.mkdir(parents=True, exist_ok=True)
    changes: list[tuple[str, bytes]] = []

    if settings is not None:
        print(f"Generating randomized maps & tables for seed {seed}…", flush=True)
        dandori_changes = build_pure_dandori_changes(store, codec, seed, settings, areas=areas)
        changes.extend(dandori_changes)

    tutorial_changes = build_tutorial_skip_changes(store, codec)
    if tutorial_changes:
        print(f"Applying tutorial/demo skip patches ({len(tutorial_changes)} table(s))…", flush=True)
        changes.extend(tutorial_changes)

    if button_style != "nintendo":
        try:
            try:
                from tools.button_prompts import ASSET_PATH as BUTTON_ATLAS_PATH, build_button_atlas_uasset
            except ImportError:
                from button_prompts import ASSET_PATH as BUTTON_ATLAS_PATH, build_button_atlas_uasset
            if BUTTON_ATLAS_PATH in store.files:
                print(f"Generating {button_style.upper()} button prompts…", flush=True)
                raw_atlas = store.read(store.files[BUTTON_ATLAS_PATH])
                patched_atlas, _ = build_button_atlas_uasset(raw_atlas, button_style)
                changes.append((BUTTON_ATLAS_PATH, patched_atlas))
        except ImportError as exc:
            print(f"Warning: button prompts unavailable ({exc}). Using Nintendo icons.", flush=True)

    if not changes:
        print("No map changes produced for this preset.", flush=True)
        return None

    with tempfile.TemporaryDirectory(prefix="p4ap-maps-", dir=output_dir) as tmp:
        tmp_patch = Path(tmp) / "patch"
        tmp_patch.mkdir()
        print(f"Encoding {len(changes)} changed asset(s) into IoStore tail patch…", flush=True)
        store.write_patch(tmp_patch, changes)
        for name in ("maps.utoc", "maps.ucas"):
            (tmp_patch / name).replace(output_dir / name)

    manifest_path.write_text(
        json.dumps({
            "signature": sig,
            "seed": seed,
            "engine": "pure-python",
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
