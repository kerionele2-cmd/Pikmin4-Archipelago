"""Extract all real Pikmin 4 treasure spawns and official names into worlds/pikmin4/real_treasures.json.

Reads build/map-sources (ActorGeneratorList) and Carrot4-Switch.pak (OtakaraName.locres)
strictly read-only.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import struct
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from build_pak_patch import (
    PAK_MAGIC,
    _cityhash_like_read_pak_entry_header_size,
    _parse_compact_entry,
    _read_fstr,
)

META_RE = re.compile(r"^\[UE:Meta[^\]]*\]")


def _clean_name(text: str) -> str:
    return META_RE.sub("", text).strip()


def _parse_locres(data: bytes) -> dict[str, str]:
    s_off, = struct.unpack_from("<q", data, 17)
    sp = s_off
    sc, = struct.unpack_from("<I", data, sp)
    sp += 4
    strings = []
    for _ in range(sc):
        s, sp = _read_fstr(data, sp)
        sp += 4
        strings.append(_clean_name(s))
    p = 25 + 4
    nc, = struct.unpack_from("<I", data, p)
    p += 4
    out: dict[str, str] = {}
    for _ in range(nc):
        p += 4
        _ns, p = _read_fstr(data, p)
        kc, = struct.unpack_from("<I", data, p)
        p += 4
        for _ in range(kc):
            p += 4
            k, p = _read_fstr(data, p)
            p += 4
            si, = struct.unpack_from("<i", data, p)
            p += 4
            out[k.upper()] = strings[si]
    return out


def read_treasure_names(romfs: Path) -> tuple[dict[str, str], dict[str, str]]:
    """Return (en_US_names, es_419_names) keyed by uppercase OTA code."""
    pak = romfs / "Carrot4/Content/Paks/Carrot4-Switch.pak"
    targets = {
        "en": "Carrot4/Content/Localization/OtakaraName/en-US/OtakaraName.locres",
        "es": "Carrot4/Content/Localization/OtakaraName/es-419/OtakaraName.locres",
    }
    found: dict[str, dict[str, str]] = {}
    with pak.open("rb") as f:
        sz = pak.stat().st_size
        f.seek(sz - 256)
        tail = f.read()
        mp = tail.rfind(struct.pack("<I", PAK_MAGIC))
        _, idx_off, idx_size = struct.unpack_from("<IQQ", tail, mp + 4)
        f.seek(idx_off)
        index = f.read(idx_size)
        off = 0
        _, off = _read_fstr(index, off)
        off += 12
        has_ph, = struct.unpack_from("<I", index, off)
        off += 4
        if has_ph:
            off += 36
        has_fd, = struct.unpack_from("<I", index, off)
        off += 4
        fd_off, fd_sz = struct.unpack_from("<QQ", index, off)
        off += 36
        enc_sz, = struct.unpack_from("<i", index, off)
        off += 4
        encoded = index[off:off + enc_sz]
        f.seek(fd_off)
        fd = f.read(fd_sz)

        dp = 0
        dc, = struct.unpack_from("<I", fd, dp)
        dp += 4
        entries: dict[str, int] = {}
        for _ in range(dc):
            dn, dp = _read_fstr(fd, dp)
            fc, = struct.unpack_from("<I", fd, dp)
            dp += 4
            for _ in range(fc):
                fn, dp = _read_fstr(fd, dp)
                eo, = struct.unpack_from("<i", fd, dp)
                dp += 4
                full = dn + fn
                for lang, rel in targets.items():
                    if full == rel:
                        entries[lang] = eo

        for lang, eo in entries.items():
            _flags, pos, unc, csz, cm = _parse_compact_entry(encoded, eo)
            hdr = _cityhash_like_read_pak_entry_header_size(cm, 1)
            f.seek(pos + hdr)
            blob = f.read(csz if cm else unc)
            raw = zlib.decompress(blob) if cm == 1 else blob
            found[lang] = _parse_locres(raw)
    return found.get("en", {}), found.get("es", {})


def collect_spawns(cache_root: Path) -> list[dict]:
    caches = [p for p in cache_root.iterdir() if p.is_dir()]
    if not caches:
        raise RuntimeError(f"No map source cache found under {cache_root}")
    cache = sorted(caches, key=lambda p: p.stat().st_mtime, reverse=True)[0]
    spawns: list[dict] = []
    seen_keys: set[tuple[str, str, int]] = set()
    for p in sorted(cache.rglob("*.json")):
        name = p.name
        if not (name.endswith("_P_Objects.json") or name.endswith("_P_Objects_Day.json")):
            continue
        if "Hero" in name:
            continue
        rel = p.relative_to(cache).as_posix()
        m_lvl = re.search(r"(Area\d{3}|Cave\d{3}_F\d{2})", rel)
        if not m_lvl:
            continue
        level = m_lvl.group(1).upper()
        data = json.loads(p.read_text(encoding="utf-8"))
        lst = data["Content"][0].get("ActorGeneratorList", []) if data.get("Content") else []
        for idx, a in enumerate(lst):
            if not isinstance(a, dict):
                continue
            path = str(a.get("SoftRefActorClass", {}).get("AssetPathName", ""))
            m = re.search(r"/Otakara/GOta([A-Za-z0-9_]+)\.", path)
            if not m:
                continue
            code = "OTA" + m.group(1).upper()
            key = (level, code, idx)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            spawns.append({"level": level, "code": code, "source": rel})
    return spawns


def main() -> None:
    romfs = Path(r"C:\Recomp Library\pluckomp\work\extract\0100B7C00933A800\v327680\romfs")
    en, es = read_treasure_names(romfs)
    spawns = collect_spawns(ROOT / "build" / "map-sources")
    # Build name -> list of codes and per-level spawns
    by_code: dict[str, dict] = {}
    for s in spawns:
        code = s["code"]
        entry = by_code.setdefault(code, {
            "name_en": en.get(code, code),
            "name_es": es.get(code, en.get(code, code)),
            "levels": [],
        })
        if s["level"] not in entry["levels"]:
            entry["levels"].append(s["level"])

    out = {
        "schema_version": 1,
        "codes": dict(sorted(by_code.items())),
        "spawns_count": len(spawns),
        "unique_codes": len(by_code),
    }
    dest = ROOT / "worlds" / "pikmin4" / "real_treasures.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {dest}: {len(by_code)} unique treasure codes, {len(spawns)} spawns.")


if __name__ == "__main__":
    main()
