"""Build a tiny UE4.27 v11 split-tail .pak patch (mission.pak) for Pikmin 4.

The original Carrot4-Switch.pak is never modified. Only the modified .locres
entries, the updated index (with recomputed SHA-1), and a new footer are
written to mission.pak. runtime/romfs.c (native/p4ap_maps.h) appends it
virtually after the original .pak when P4AP_MAP_DIR contains mission.pak.
"""

from __future__ import annotations

import argparse
from hashlib import sha1
from pathlib import Path
import struct
import zlib

PAK_MAGIC = 0x5A6F12E1
PAK_REL = "Carrot4/Content/Paks/Carrot4-Switch.pak"
LOCRES_MAGIC = b"\x0e\x14\x74\x75\x67\x4a\x03\xfc\x4a\x15\x90\x9d\xc3\x37\x7f\x1b"


def _read_fstr(buf: bytes, off: int) -> tuple[str, int]:
    n, = struct.unpack_from("<i", buf, off)
    off += 4
    if n == 0:
        return "", off
    if n < 0:
        c = -n
        return buf[off:off + c * 2].decode("utf-16-le").rstrip("\x00"), off + c * 2
    return buf[off:off + n].decode("utf-8").rstrip("\x00"), off + n


def _write_fstr(text: str, force_utf16: bool = False) -> bytes:
    if not text:
        return struct.pack("<i", 0)
    if not force_utf16:
        try:
            raw = text.encode("ascii") + b"\x00"
            return struct.pack("<i", len(raw)) + raw
        except UnicodeEncodeError:
            pass
    raw = text.encode("utf-16-le") + b"\x00\x00"
    return struct.pack("<i", -(len(raw) // 2)) + raw


def patch_locres(data: bytes, replacements: dict[tuple[str, str], str]) -> tuple[bytes, int]:
    """Replace localized string values by (namespace, key) in a UE4 v2/v3 .locres."""
    if data[:16] != LOCRES_MAGIC:
        raise ValueError("Formato .locres incompatible.")
    ver = data[16]
    if ver < 2:
        raise ValueError(f"Versión .locres no soportada: {ver}")
    arr_off, = struct.unpack_from("<q", data, 17)
    header_and_keys = data[:arr_off]

    # Parse existing string table
    soff = arr_off
    count, = struct.unpack_from("<i", data, soff)
    soff += 4
    strings: list[str] = []
    refs: list[int] = []
    for _ in range(count):
        s, soff = _read_fstr(data, soff)
        ref, = struct.unpack_from("<i", data, soff)
        soff += 4
        strings.append(s)
        refs.append(ref)

    # Walk namespaces & keys to locate indices to update
    off = 17 + 8 + 4  # magic(16) + ver(1) + arr_off(8) + entries_count(4)
    ns_count, = struct.unpack_from("<i", data, off)
    off += 4
    changed = 0
    for _ in range(ns_count):
        off += 4  # ns hash
        ns, off = _read_fstr(data, off)
        k_count, = struct.unpack_from("<i", data, off)
        off += 4
        for _ in range(k_count):
            off += 4  # key hash
            k, off = _read_fstr(data, off)
            off += 4  # source hash
            idx, = struct.unpack_from("<i", data, off)
            off += 4
            if (ns, k) in replacements and 0 <= idx < len(strings):
                new_val = replacements[(ns, k)]
                if strings[idx] != new_val:
                    strings[idx] = new_val
                    changed += 1

    if not changed:
        return data, 0

    # Rebuild string table preserving exact indices and ref counts
    table = bytearray(struct.pack("<i", len(strings)))
    for s, ref in zip(strings, refs):
        table.extend(_write_fstr(s))
        table.extend(struct.pack("<i", ref))
    return header_and_keys + bytes(table), changed


def _cityhash_like_read_pak_entry_header_size(c_method: int, c_blocks: int) -> int:
    # Inline FPakEntry for UE4 v11:
    # offset(8) + size(8) + uncompressed(8) + method(4) + hash(20)
    # + [blocks_count(4) + blocks*(start(8)+end(8))] + encrypted(1) + block_size(4)
    size = 8 + 8 + 8 + 4 + 20 + 1 + 4
    if c_method != 0:
        size += 4 + c_blocks * 16
    return size


def _encode_inline_entry(comp_data: bytes, raw_data: bytes, c_method: int = 1) -> bytes:
    """Serialize an inline UE4.27 v11 FPakEntry header + payload."""
    hdr_sz = _cityhash_like_read_pak_entry_header_size(c_method, 1)
    # In UE4 v11 compressed block offsets are relative to the start of the FPakEntry.
    block_start = hdr_sz
    block_end = hdr_sz + len(comp_data)
    parts = [
        struct.pack("<QQQ", 0, len(comp_data), len(raw_data)),
        struct.pack("<I", c_method),
        sha1(comp_data).digest(),
        struct.pack("<I", 1),
        struct.pack("<QQ", block_start, block_end),
        struct.pack("<BI", 0, len(raw_data)),
    ]
    return b"".join(parts) + comp_data


def _parse_compact_entry(encoded: bytes, eoff: int) -> tuple[int, int, int, int, int]:
    """Return (flags, pos, unc_size, comp_size, c_method)."""
    flags, = struct.unpack_from("<I", encoded, eoff)
    c_method = (flags >> 23) & 0x3F
    b_off_32 = bool(flags & (1 << 31))
    b_unc_32 = bool(flags & (1 << 30))
    b_sz_32 = bool(flags & (1 << 29))
    c_blocks = (flags >> 6) & 0xFFFF
    eo = eoff + 4
    if c_method != 0 and c_blocks != 1:
        eo += 4
    if b_off_32:
        pos, = struct.unpack_from("<I", encoded, eo)
        eo += 4
    else:
        pos, = struct.unpack_from("<Q", encoded, eo)
        eo += 8
    if b_unc_32:
        unc, = struct.unpack_from("<I", encoded, eo)
        eo += 4
    else:
        unc, = struct.unpack_from("<Q", encoded, eo)
        eo += 8
    if c_method == 0:
        sz = unc
    elif b_sz_32:
        sz, = struct.unpack_from("<I", encoded, eo)
        eo += 4
    else:
        sz, = struct.unpack_from("<Q", encoded, eo)
        eo += 8
    return flags, pos, unc, sz, c_method


def build_mission_pak(
    romfs: Path,
    output_dir: Path,
    goal_text: str,
    title_text: str = "Ganar Archipelago",
    client_text: str = "Archipelago",
) -> Path:
    """Create mission.pak tail patch for Carrot4-Switch.pak."""
    pak_path = romfs / PAK_REL
    pak_size = pak_path.stat().st_size
    if pak_size >= 0xFFFFFFFF:
        raise ValueError("Carrot4-Switch.pak exceeds 32-bit offset limit.")

    with pak_path.open("rb") as f:
        f.seek(pak_size - 256)
        raw_tail = f.read()
        magic_pos = raw_tail.rfind(struct.pack("<I", PAK_MAGIC))
        if magic_pos == -1:
            raise ValueError("No se encontró el footer de Carrot4-Switch.pak.")
        footer = bytearray(raw_tail[magic_pos - 17:])  # Guid(16) + bEncryptedIndex(1) + magic(4) + ...
        ver, idx_off, idx_size = struct.unpack_from("<IQQ", raw_tail, magic_pos + 4)
        if ver != 11 or raw_tail[magic_pos - 1] != 0:
            raise ValueError("Versión o cifrado de Carrot4-Switch.pak no soportado.")
        f.seek(idx_off)
        index = bytearray(f.read(idx_size))

        # Parse index header to locate encoded_entries and FullDirectoryIndex
        off = 0
        _mount, off = _read_fstr(index, off)
        _num_entries, = struct.unpack_from("<I", index, off)
        off += 4
        _ph_seed, = struct.unpack_from("<Q", index, off)
        off += 8
        has_ph, = struct.unpack_from("<I", index, off)
        off += 4
        if has_ph:
            off += 16 + 20
        has_fd, = struct.unpack_from("<I", index, off)
        off += 4
        if not has_fd:
            raise ValueError("Carrot4-Switch.pak no tiene FullDirectoryIndex.")
        fd_off, fd_sz = struct.unpack_from("<QQ", index, off)
        off += 36
        enc_sz, = struct.unpack_from("<i", index, off)
        off += 4
        enc_start = off
        enc_end = off + enc_sz
        encoded = bytearray(index[enc_start:enc_end])

        f.seek(fd_off)
        fd = f.read(fd_sz)

        # Build lookup of target files -> compact entry offset
        mission_targets = {
            f"Carrot4/Content/Localization/MainMission/{lang}/MainMission.locres"
            for lang in ("es-419", "es", "en-US", "en-GB")
        }
        npc_targets = {
            f"Carrot4/Content/Localization/NpcName/{lang}/NpcName.locres"
            for lang in ("es-419", "es", "en-US", "en-GB")
        }
        area_targets = {
            f"Carrot4/Content/Localization/AreaSelectDay/{lang}/AreaSelectDay.locres"
            for lang in ("es-419", "es", "en-US", "en-GB")
        }
        idcard_targets = {
            f"Carrot4/Content/Localization/IDCard/{lang}/IDCard.locres"
            for lang in ("es-419", "es", "en-US", "en-GB")
        }
        target_entries: dict[str, int] = {}
        doff = 0
        num_dirs, = struct.unpack_from("<i", fd, doff)
        doff += 4
        for _ in range(num_dirs):
            dname, doff = _read_fstr(fd, doff)
            num_files, = struct.unpack_from("<i", fd, doff)
            doff += 4
            for _ in range(num_files):
                fname, doff = _read_fstr(fd, doff)
                eoff, = struct.unpack_from("<i", fd, doff)
                doff += 4
                full = dname + fname
                if full in mission_targets or full in npc_targets or full in area_targets or full in idcard_targets:
                    target_entries[full] = eoff

        tail = bytearray()
        patched_count = 0
        for rel, eoff in sorted(target_entries.items()):
            flags, pos, unc, sz, c_method = _parse_compact_entry(encoded, eoff)
            if c_method != 1:
                continue
            hdr_sz = _cityhash_like_read_pak_entry_header_size(1, 1)
            f.seek(pos + hdr_sz)
            raw_locres = zlib.decompress(f.read(sz))
            if len(raw_locres) != unc:
                raise ValueError(f"Tamaño descomprimido inválido para {rel}")

            if rel in mission_targets:
                repl = {
                    ("MainMission", "Main_05_Olimar_Parent"): title_text,
                    ("MainMission", "Main_05_Olimar_Child_01_Info"): goal_text,
                    ("MainMission", "Main_05_Olimar_Child_01_Purpose"): title_text,
                }
            elif rel in area_targets:
                is_en = "/en-" in rel
                hint = "Requires AP Area Pass" if is_en else "Requiere Pase AP"
                repl = {
                    ("AreaSelectDay", "AreaUnlockHint"): hint,
                }
            elif rel in idcard_targets:
                is_en = "/en-" in rel
                bio = (
                    "An average Archipelago player\r\nand Pikmin 4 enjoyer."
                    if is_en
                    else "Un jugador promedio de Archipelago\r\ny gustador de Pikmin 4."
                )
                repl = {
                    ("IDCard", "Player_Planet"): "Archipelago",
                    ("IDCard", "Player_Info"): bio,
                }
            else:
                repl = {
                    ("NpcName", "SV001"): client_text,
                }
            new_locres, changed = patch_locres(raw_locres, repl)
            if not changed:
                continue

            comp = zlib.compress(new_locres, 6)
            record = _encode_inline_entry(comp, new_locres, 1)
            new_pos = pak_size + len(tail)
            if new_pos >= 0xFFFFFFFF:
                raise ValueError("El parche excede el límite de 32 bits.")
            tail.extend(record)

            # Update 16-byte compact FPakEntry (flags + off32 + unc32 + sz32)
            new_flags = flags | (1 << 31) | (1 << 30) | (1 << 29)
            struct.pack_into("<IIII", encoded, eoff, new_flags, new_pos, len(new_locres), len(comp))
            patched_count += 1

    if not patched_count:
        raise ValueError("No se actualizó ninguna entrada .locres.")

    # Write updated index and footer at the end of mission.pak
    index[enc_start:enc_end] = encoded
    new_idx_off = pak_size + len(tail)
    new_idx_size = len(index)
    new_idx_hash = sha1(index).digest()
    tail.extend(index)

    # Locate magic inside footer and update index_off, index_size, hash
    fm = footer.rfind(struct.pack("<I", PAK_MAGIC))
    struct.pack_into("<IQQ", footer, fm + 4, 11, new_idx_off, new_idx_size)
    footer[fm + 24:fm + 44] = new_idx_hash
    tail.extend(footer)

    output_dir.mkdir(parents=True, exist_ok=True)
    out = output_dir / "mission.pak"
    out.write_bytes(tail)
    print(f"Mission pak patch ready: {out} ({len(tail)} bytes, {patched_count} .locres files)")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--romfs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--goal-file", type=Path, required=True)
    parser.add_argument("--title", default="Ganar Archipelago")
    parser.add_argument("--client", default="Archipelago")
    args = parser.parse_args()
    goal_text = args.goal_file.read_text(encoding="utf-8").strip()
    build_mission_pak(args.romfs, args.output, goal_text, args.title, args.client)


if __name__ == "__main__":
    main()
