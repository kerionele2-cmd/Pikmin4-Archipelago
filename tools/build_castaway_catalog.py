"""Extract official SVxxx castaway names (en-US / es-419) from NpcName.locres into worlds/pikmin4/real_castaways.json."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import struct
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_pak_patch import (  # noqa: E402
    PAK_MAGIC,
    PAK_REL,
    _cityhash_like_read_pak_entry_header_size,
    _parse_compact_entry,
    _read_fstr,
)

META_RE = re.compile(r"\[UE:[^\]]*\]")
OUTPUT = ROOT / "worlds" / "pikmin4" / "real_castaways.json"


def _strip_meta(text: str) -> str:
    return META_RE.sub("", text).strip()


def _parse_locres_sv(raw: bytes) -> dict[str, str]:
    arr_off, = struct.unpack_from("<q", raw, 17)
    soff = arr_off
    cnt, = struct.unpack_from("<i", raw, soff)
    soff += 4
    strings: list[str] = []
    for _ in range(cnt):
        s, soff = _read_fstr(raw, soff)
        soff += 4
        strings.append(_strip_meta(s))
    ko = 29
    nsc, = struct.unpack_from("<i", raw, ko)
    ko += 4
    out: dict[str, str] = {}
    for _ in range(nsc):
        ko += 4
        _ns, ko = _read_fstr(raw, ko)
        kc, = struct.unpack_from("<i", raw, ko)
        ko += 4
        for _ in range(kc):
            ko += 4
            key, ko = _read_fstr(raw, ko)
            ko += 4
            sidx, = struct.unpack_from("<i", raw, ko)
            ko += 4
            if key.startswith("SV") and 0 <= sidx < len(strings):
                out[key] = strings[sidx]
    return out


def extract_castaways(romfs: Path) -> dict:
    pak = romfs / PAK_REL
    sz = pak.stat().st_size
    langs = {"en-US": {}, "es-419": {}}
    with pak.open("rb") as f:
        f.seek(sz - 256)
        tail = f.read()
        mp = tail.rfind(struct.pack("<I", PAK_MAGIC))
        _ver, idx_off, idx_size = struct.unpack_from("<IQQ", tail, mp + 4)
        f.seek(idx_off)
        idx = f.read(idx_size)
        off = 0
        _, off = _read_fstr(idx, off)
        off += 4 + 8
        hp, = struct.unpack_from("<I", idx, off)
        off += 4 + (36 if hp else 0)
        _hf, = struct.unpack_from("<I", idx, off)
        off += 4
        fd_off, fd_sz = struct.unpack_from("<QQ", idx, off)
        off += 36
        enc_sz, = struct.unpack_from("<i", idx, off)
        off += 4
        encoded = idx[off:off + enc_sz]
        f.seek(fd_off)
        fd = f.read(fd_sz)
        doff = 0
        nd, = struct.unpack_from("<i", fd, doff)
        doff += 4
        for _ in range(nd):
            dname, doff = _read_fstr(fd, doff)
            nf, = struct.unpack_from("<i", fd, doff)
            doff += 4
            for _ in range(nf):
                fname, doff = _read_fstr(fd, doff)
                eoff, = struct.unpack_from("<i", fd, doff)
                doff += 4
                full = dname + fname
                for lang in langs:
                    if full == f"Carrot4/Content/Localization/NpcName/{lang}/NpcName.locres":
                        _flags, pos, _unc, csz, cm = _parse_compact_entry(encoded, eoff)
                        if cm != 1:
                            continue
                        hdr = _cityhash_like_read_pak_entry_header_size(1, 1)
                        f.seek(pos + hdr)
                        raw = zlib.decompress(f.read(csz))
                        langs[lang] = _parse_locres_sv(raw)

    codes: dict[str, dict] = {}
    all_keys = sorted(k for k in set(langs["en-US"]) | set(langs["es-419"]) if not k.endswith("_Nickname"))
    for key in all_keys:
        entry = {
            "name_en": langs["en-US"].get(key, key),
            "name_es": langs["es-419"].get(key, langs["en-US"].get(key, key)),
        }
        nick_en = langs["en-US"].get(f"{key}_Nickname")
        nick_es = langs["es-419"].get(f"{key}_Nickname")
        if nick_en or nick_es:
            entry["nickname_en"] = nick_en or nick_es
            entry["nickname_es"] = nick_es or nick_en
        codes[key] = entry
    return {"schema_version": 1, "codes": codes}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--romfs", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    data = extract_castaways(args.romfs)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(data['codes'])} castaways to {args.output}")


if __name__ == "__main__":
    main()
