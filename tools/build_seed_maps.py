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
import struct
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
SEED_SPEED_OPTIONS = ("vanilla", "4x", "10x")
SEED_SPEED_MULTIPLIERS = {"vanilla": 1.0, "4x": 4.0, "10x": 10.0}
OATCHI_SPEED_OPTIONS = ("vanilla", "2x", "4x")
OATCHI_SPEED_MULTIPLIERS = {"vanilla": 1.0, "2x": 2.0, "4x": 4.0}
PIKMIN_HEAD_ASSET = "Placeables/Pikmin/GPikminHead.uasset"
PIKMIN_HEAD_VANILLA_GRAVITY = 0.25
TEKI_PARAM_TABLE = "Core/GActor/DT_TekiParameter.uasset"
MOVE_SPEED_TABLE = "Core/GActor/DT_MoveSpeedRate.uasset"


def patch_oatchi_carry_speed_datatable(codec, raw: bytes, speed: str) -> bytes | None:
    """Scale HappyOtakara.MoveSpeedRate in DT_MoveSpeedRate.uasset for faster Oatchi carrying."""
    mult = OATCHI_SPEED_MULTIPLIERS.get(speed, 1.0)
    if mult == 1.0:
        return None
    dec = codec.decode(MOVE_SPEED_TABLE, raw)
    rows = dec["Content"][1]["Rows"]
    row = rows.get("HappyOtakara")
    if not isinstance(row, dict) or not isinstance(row.get("MoveSpeedRate"), (int, float)):
        return None
    base = float(row["MoveSpeedRate"])
    if base <= 0.0:
        return None
    row["MoveSpeedRate"] = min(4.0, base * mult)
    return codec.encode(MOVE_SPEED_TABLE, dec)


def zero_creature_sparklium_datatable(codec, raw: bytes) -> tuple[bytes, int] | None:
    """Set Kira (Sparklium) to 0 for every creature row in DT_TekiParameter.uasset.

    Leaves Poko untouched so Olimar's Shipwreck Tale economy stays intact.
    """
    doc = codec.decode_datatable(raw)
    rows = doc.get("rows")
    if not isinstance(rows, dict):
        return None
    changed = 0
    for row in rows.values():
        if isinstance(row, dict) and isinstance(row.get("Kira"), (int, float)) and row["Kira"] > 0:
            row["Kira"] = 0
            changed += 1
    if not changed:
        return None
    return codec.encode_datatable(doc), changed


def patch_seed_gravity_uasset(raw: bytes, speed: str) -> bytes | None:
    """Scale GPikminHead.GravityScale in-place for faster sprout/seed fall speed."""
    mult = SEED_SPEED_MULTIPLIERS.get(speed, 1.0)
    if mult == 1.0 or len(raw) < 64:
        return None
    hdr = struct.unpack_from("<16I", raw, 0)
    header_size, nm_off, hashes_off = hdr[5], hdr[6], hdr[7]
    if not (0 < nm_off < hashes_off <= len(raw) and 0 < header_size < len(raw)):
        return None
    names: list[str] = []
    pos = nm_off
    while pos + 2 <= hashes_off:
        marker = (raw[pos] << 8) | raw[pos + 1]
        pos += 2
        length = marker & 0x7FFF
        if length == 0:
            break
        if marker & 0x8000:
            if pos + length * 2 > hashes_off:
                break
            names.append(raw[pos:pos + length * 2].decode("utf-16-le", errors="replace"))
            pos += length * 2
        else:
            if pos + length > hashes_off:
                break
            names.append(raw[pos:pos + length].decode("ascii", errors="replace"))
            pos += length
    try:
        gravity_idx = names.index("GravityScale")
        float_idx = names.index("FloatProperty")
    except ValueError:
        return None
    pattern = struct.pack("<IIIII", gravity_idx, 0, float_idx, 0, 4)
    hit = raw.find(pattern, header_size)
    if hit < 0 or hit + 29 > len(raw):
        return None
    arr_idx, has_guid = struct.unpack_from("<IB", raw, hit + 20)
    if arr_idx != 0 or has_guid != 0:
        return None
    old_val = struct.unpack_from("<f", raw, hit + 25)[0]
    if abs(old_val - PIKMIN_HEAD_VANILLA_GRAVITY) > 1e-4:
        return None
    out = bytearray(raw)
    struct.pack_into("<f", out, hit + 25, PIKMIN_HEAD_VANILLA_GRAVITY * mult)
    return bytes(out)


def _preset_signature(
    romfs: Path,
    seed: str,
    settings: dict | None,
    button_style: str,
    seed_speed: str = "10x",
    skip_tutorials: bool = True,
    skip_cutscenes: bool = True,
    skip_chatter: bool = True,
    no_creature_sparklium: bool = True,
    oatchi_carry_speed: str = "2x",
) -> str:
    payload = {
        "v": 23,
        "engine": "pure-python",
        "romfs": str(romfs.resolve()),
        "seed": seed,
        "settings": settings,
        "skip_tutorials": bool(skip_tutorials),
        "skip_cutscenes": bool(skip_cutscenes),
        "skip_chatter": bool(skip_chatter),
        "no_creature_sparklium": bool(no_creature_sparklium),
        "seed_speed": seed_speed,
        "oatchi_carry_speed": oatchi_carry_speed,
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
    seed_speed: str = "10x",
    skip_tutorials: bool = True,
    skip_cutscenes: bool = True,
    skip_chatter: bool = True,
    no_creature_sparklium: bool = True,
    oatchi_carry_speed: str = "2x",
) -> Path | None:
    """Generate (or reuse cached) maps.utoc + maps.ucas for a seed, preset, buttons, and QoL options."""
    button_style = (button_style or "nintendo").strip().lower()
    if button_style not in BUTTON_STYLES:
        raise ValueError(f"Unsupported button style: {button_style!r}")
    seed_speed = (seed_speed or "10x").strip().lower()
    if seed_speed not in SEED_SPEED_OPTIONS:
        seed_speed = "10x"
    oatchi_carry_speed = (oatchi_carry_speed or "2x").strip().lower()
    if oatchi_carry_speed not in OATCHI_SPEED_OPTIONS:
        oatchi_carry_speed = "2x"

    settings: dict | None = None
    if preset_path is not None:
        preset_data = json.loads(preset_path.read_text(encoding="utf-8"))
        settings = _normalize_settings(preset_data)

    sig = _preset_signature(
        romfs,
        seed,
        settings,
        button_style,
        seed_speed=seed_speed,
        skip_tutorials=skip_tutorials,
        skip_cutscenes=skip_cutscenes,
        skip_chatter=skip_chatter,
        no_creature_sparklium=no_creature_sparklium,
        oatchi_carry_speed=oatchi_carry_speed,
    )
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

    tutorial_changes = build_tutorial_skip_changes(
        store,
        codec,
        skip_tutorials=skip_tutorials,
        skip_cutscenes=skip_cutscenes,
        skip_chatter=skip_chatter,
    )
    if tutorial_changes:
        print(f"Applying tutorial/demo skip patches ({len(tutorial_changes)} table(s))…", flush=True)
        changes.extend(tutorial_changes)

    if no_creature_sparklium and TEKI_PARAM_TABLE in store.files:
        existing_idx = next((i for i, (p, _) in enumerate(changes) if p == TEKI_PARAM_TABLE), None)
        teki_raw = changes[existing_idx][1] if existing_idx is not None else store.read(store.files[TEKI_PARAM_TABLE])
        patched_teki = zero_creature_sparklium_datatable(codec, teki_raw)
        if patched_teki is not None:
            new_bytes, n_rows = patched_teki
            print(f"Zeroing creature Sparklium (Kira=0 on {n_rows} enemies)…", flush=True)
            if existing_idx is not None:
                changes[existing_idx] = (TEKI_PARAM_TABLE, new_bytes)
            else:
                changes.append((TEKI_PARAM_TABLE, new_bytes))

    if oatchi_carry_speed != "vanilla" and MOVE_SPEED_TABLE in store.files:
        raw_speed = store.read(store.files[MOVE_SPEED_TABLE])
        patched_speed = patch_oatchi_carry_speed_datatable(codec, raw_speed, oatchi_carry_speed)
        if patched_speed is not None:
            print(f"Applying Oatchi carry speed patch ({oatchi_carry_speed})…", flush=True)
            changes.append((MOVE_SPEED_TABLE, patched_speed))

    if seed_speed != "vanilla" and PIKMIN_HEAD_ASSET in store.files:
        raw_head = bytes(store.read(store.files[PIKMIN_HEAD_ASSET]))
        patched_head = patch_seed_gravity_uasset(raw_head, seed_speed)
        if patched_head is not None:
            print(f"Applying fast seed drop patch ({seed_speed})…", flush=True)
            changes.append((PIKMIN_HEAD_ASSET, patched_head))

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
            "seed_speed": seed_speed,
            "oatchi_carry_speed": oatchi_carry_speed,
            "skip_tutorials": bool(skip_tutorials),
            "skip_cutscenes": bool(skip_cutscenes),
            "skip_chatter": bool(skip_chatter),
            "no_creature_sparklium": bool(no_creature_sparklium),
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
    parser.add_argument("--seed-speed", default="10x", choices=SEED_SPEED_OPTIONS)
    parser.add_argument("--oatchi-carry-speed", default="2x", choices=OATCHI_SPEED_OPTIONS)
    parser.add_argument("--no-skip-tutorials", action="store_true")
    parser.add_argument("--no-skip-cutscenes", action="store_true")
    parser.add_argument("--no-skip-chatter", action="store_true")
    parser.add_argument("--allow-creature-sparklium", action="store_true")
    parser.add_argument("--maps", nargs="*", help="Optional subset of map names (e.g. Area001 Cave001_F00)")
    args = parser.parse_args()
    build_seed_maps(
        args.romfs,
        args.preset,
        args.seed,
        args.output,
        args.maps,
        args.button_style,
        seed_speed=args.seed_speed,
        skip_tutorials=not args.no_skip_tutorials,
        skip_cutscenes=not args.no_skip_cutscenes,
        skip_chatter=not args.no_skip_chatter,
        no_creature_sparklium=not args.allow_creature_sparklium,
        oatchi_carry_speed=args.oatchi_carry_speed,
    )


if __name__ == "__main__":
    main()
