"""Self-contained pure-Python codec for Pikmin 4 v2.0.0 UE4.27 Zen IoStore assets.

Supports reading `global.ucas` name maps and decoding/encoding:
  - `ActorPlacementInfoAsset` (`AP_*`)
  - `DataTable` (`DT_*`)

Preserves original header metadata, import/export handles, existing FName
indices, and trailing bytes so unmodified assets round-trip byte-for-byte.
"""

from __future__ import annotations

from pathlib import Path
import struct
from typing import Any

try:
    from tools.p4_cityhash import cityhash64
except ImportError:
    from p4_cityhash import cityhash64

_NAME_HASH_ALGO = 0x00000000C1640000  # 3244556288 (CityHash64 UE4 algorithm id)
_SPECIAL_STRUCTS = frozenset({
    "Vector2D", "Vector", "Vector4", "Quat", "NavAgentSelector",
    "Color", "LinearColor", "Rotator", "SoftObjectPath", "Guid", "IntPoint",
})
_GLOBAL_IMPORT_MASK = 0x4000000000000000
_SCRIPT_IMPORT_MASK = 0x4000000000000000
_NONE = "None"


def _align(offset: int, alignment: int = 8) -> int:
    rem = offset % alignment
    return offset if rem == 0 else offset + (alignment - rem)


def _name_hash(name: str) -> int:
    try:
        raw = name.encode("ascii")
        return cityhash64(raw.lower())
    except UnicodeEncodeError:
        return cityhash64(name.encode("utf-16-le"))


def _read_name_entries(buf: bytes | bytearray, start: int, end: int) -> list[str]:
    names: list[str] = []
    pos = start
    while pos < end:
        hdr = (buf[pos] << 8) | buf[pos + 1]
        pos += 2
        is_utf16 = bool(hdr & 0x8000)
        length = hdr & 0x7FFF
        if length == 0:
            break
        if is_utf16:
            byte_len = length * 2
            names.append(buf[pos:pos + byte_len].decode("utf-16-le"))
            pos += byte_len
        else:
            names.append(buf[pos:pos + length].decode("ascii"))
            pos += length
    return names


def _encode_name_entries(names: list[str]) -> tuple[bytes, bytes]:
    str_buf = bytearray()
    hash_buf = bytearray(struct.pack("<Q", _NAME_HASH_ALGO))
    for name in names:
        try:
            raw = name.encode("ascii")
            if len(raw) > 0x7FFF:
                raise ValueError(f"FName too long: {len(raw)}")
            str_buf.extend(struct.pack(">H", len(raw)))
            str_buf.extend(raw)
            hash_buf.extend(struct.pack("<Q", cityhash64(raw.lower())))
        except UnicodeEncodeError:
            raw = name.encode("utf-16-le")
            char_len = len(raw) // 2
            if char_len > 0x7FFF:
                raise ValueError(f"UTF-16 FName too long: {char_len}")
            str_buf.extend(struct.pack(">H", 0x8000 | char_len))
            str_buf.extend(raw)
            hash_buf.extend(struct.pack("<Q", cityhash64(raw)))
    return bytes(str_buf), bytes(hash_buf)


def decode_global_names(global_ucas: bytes | bytearray) -> dict[int, str]:
    """Decode FNameEntryId -> string table from Pikmin 4's global.ucas."""
    # Pikmin 4 v2.0.0 global.ucas layout:
    #   [0..4]                  uint32 num_script_objects
    #   [4 .. 4+N*32]           FScriptObjectEntry[N]
    #   [4+N*32 .. 4+N*32+12]   FNameBatch header (12 bytes)
    #   [4+N*32+12 .. algo_off] packed FSerializedNameHeader + bytes entries
    #   [algo_off .. algo_off+8] uint64 algo_id (0xC1640000)
    #   [algo_off+8 .. end]     uint64 CityHash64[M]
    algo_bytes = struct.pack("<Q", _NAME_HASH_ALGO)
    num_objs = struct.unpack_from("<I", global_ucas, 0)[0]
    names_start = 4 + num_objs * 32 + 12
    algo_off = global_ucas.find(algo_bytes, names_start)
    if algo_off == -1:
        raise ValueError("Could not locate FName hash table in global.ucas.")
    num_hashes = (len(global_ucas) - (algo_off + 8)) // 8
    names: dict[int, str] = {}
    pos = names_start
    for i in range(num_hashes):
        hdr = (global_ucas[pos] << 8) | global_ucas[pos + 1]
        pos += 2
        is_utf16 = bool(hdr & 0x8000)
        length = hdr & 0x7FFF
        if is_utf16:
            blen = length * 2
            names[i] = bytes(global_ucas[pos:pos + blen]).decode("utf-16-le")
            pos += blen
        else:
            names[i] = bytes(global_ucas[pos:pos + length]).decode("ascii")
            pos += length
    return names


class _Reader:
    __slots__ = ("buf", "pos")

    def __init__(self, buf: bytes | bytearray, pos: int = 0) -> None:
        self.buf = buf
        self.pos = pos

    def u8(self) -> int:
        v = self.buf[self.pos]
        self.pos += 1
        return v

    def u16(self) -> int:
        v, = struct.unpack_from("<H", self.buf, self.pos)
        self.pos += 2
        return v

    def i32(self) -> int:
        v, = struct.unpack_from("<i", self.buf, self.pos)
        self.pos += 4
        return v

    def u32(self) -> int:
        v, = struct.unpack_from("<I", self.buf, self.pos)
        self.pos += 4
        return v

    def u64(self) -> int:
        v, = struct.unpack_from("<Q", self.buf, self.pos)
        self.pos += 8
        return v

    def f32(self) -> float:
        v, = struct.unpack_from("<f", self.buf, self.pos)
        self.pos += 4
        return v

    def bytes(self, n: int) -> bytes:
        out = bytes(self.buf[self.pos:self.pos + n])
        self.pos += n
        return out


class _Writer:
    __slots__ = ("out",)

    def __init__(self) -> None:
        self.out = bytearray()

    def u8(self, v: int) -> None:
        self.out.append(v & 0xFF)

    def u16(self, v: int) -> None:
        self.out.extend(struct.pack("<H", v & 0xFFFF))

    def i32(self, v: int) -> None:
        self.out.extend(struct.pack("<i", v))

    def u32(self, v: int) -> None:
        self.out.extend(struct.pack("<I", v))

    def u64(self, v: int) -> None:
        self.out.extend(struct.pack("<Q", v))

    def f32(self, v: float) -> None:
        self.out.extend(struct.pack("<f", v))

    def raw(self, data: bytes | bytearray) -> None:
        self.out.extend(data)


class P4UAssetCodec:
    """Decode & encode Pikmin 4 v2.0.0 ActorPlacementInfoAsset & DataTable assets."""

    def __init__(self, global_ucas: bytes | bytearray) -> None:
        self.global_names = decode_global_names(global_ucas)
        self.global_inverse: dict[str, int] = {v: k for k, v in self.global_names.items()}

    # ── FName helpers ──
    def _read_fname(self, r: _Reader, names: list[str]) -> str:
        idx = r.u32()
        num = r.u32()
        if idx >= len(names):
            raise ValueError(f"FName index out of range: {idx} >= {len(names)}")
        base = names[idx]
        return base if num == 0 else f"{base}__{num - 1}"

    def _split_fname(self, value: str, name_map: dict[str, int], names: list[str]) -> tuple[int, int]:
        if value in name_map:
            return name_map[value], 0
        if "__" in value:
            base, suffix = value.rsplit("__", 1)
            if suffix.isdigit():
                num = int(suffix) + 1
                if base not in name_map:
                    name_map[base] = len(names)
                    names.append(base)
                return name_map[base], num
        idx = len(names)
        name_map[value] = idx
        names.append(value)
        return idx, 0

    def _write_fname(self, w: _Writer, value: str, name_map: dict[str, int], names: list[str]) -> None:
        idx, num = self._split_fname(value, name_map, names)
        w.u32(idx)
        w.u32(num)

    # ── Raw asset parser ──
    def _parse_header(self, data: bytes | bytearray) -> dict[str, Any]:
        (
            fm_name, fm_src, pkg_flags, cooked_hdr_sz,
            nm_off, nm_sz, hash_off, hash_sz,
            imp_off, exp_off, bnd_off, graph_off, graph_sz, _pad
        ) = struct.unpack_from("<QQIIIIIIIIIIIi", data, 0)
        names = _read_name_entries(data, nm_off, nm_off + nm_sz)
        imp_bytes = bytes(data[imp_off:exp_off])
        exp_bytes = bytes(data[exp_off:bnd_off])
        bnd_bytes = bytes(data[bnd_off:graph_off])
        graph_bytes = bytes(data[graph_off:graph_off + graph_sz])
        serial_start = graph_off + graph_sz
        if len(exp_bytes) != 72:
            raise ValueError(f"Expected 1 export entry (72 bytes), got {len(exp_bytes)}")
        exp_entry = struct.unpack_from("<QQQQQQQQQ", exp_bytes, 0)
        # Object serial offset in UE4.27 Zen header is relative to package end of header.
        serial_off, serial_sz = exp_entry[0], exp_entry[1]
        return {
            "fm_name": fm_name,
            "fm_src": fm_src,
            "pkg_flags": pkg_flags,
            "cooked_hdr_sz": cooked_hdr_sz,
            "nm_off": nm_off,
            "names": names,
            "imp_bytes": imp_bytes,
            "exp_entry": exp_entry,
            "bnd_bytes": bnd_bytes,
            "graph_bytes": graph_bytes,
            "serial_start": serial_start,
            "serial_off": serial_off,
            "serial_sz": serial_sz,
            "hash_pad": hash_off - (nm_off + nm_sz),
        }

    # ── Tagged property reader ──
    def _read_props(self, r: _Reader, names: list[str]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        """Read FPropertyTag sequence until 'None'. Returns (values, schema)."""
        values: dict[str, Any] = {}
        meta: list[dict[str, Any]] = []
        while True:
            pname = self._read_fname(r, names)
            if pname == _NONE:
                break
            ptype = self._read_fname(r, names)
            psize = r.u64()
            val, pmeta = self._read_prop_value(r, names, pname, ptype, psize)
            values[pname] = val
            meta.append({"name": pname, "type": ptype, "meta": pmeta})
        return values, meta

    def _read_special_struct(self, r: _Reader, names: list[str], stype: str) -> Any:
        if stype == "Vector2D":
            return {"X": r.f32(), "Y": r.f32()}
        if stype == "Vector":
            return {"X": r.f32(), "Y": r.f32(), "Z": r.f32()}
        if stype in ("Vector4", "Quat"):
            return {"X": r.f32(), "Y": r.f32(), "Z": r.f32(), "W": r.f32()}
        if stype == "Rotator":
            return {"Pitch": r.f32(), "Yaw": r.f32(), "Roll": r.f32()}
        if stype == "Color":
            b, g, red, a = r.u8(), r.u8(), r.u8(), r.u8()
            return {"B": b, "G": g, "R": red, "A": a}
        if stype == "LinearColor":
            return {"R": r.f32(), "B": r.f32(), "G": r.f32(), "A": r.f32()}
        if stype == "IntPoint":
            return {"X": r.i32(), "Y": r.i32()}
        if stype == "NavAgentSelector":
            return {"PackedBits": r.u32()}
        if stype == "SoftObjectPath":
            return {"AssetPathName": self._read_fname(r, names), "SubPathString": r.i32()}
        if stype == "Guid":
            return r.bytes(16).hex()
        raise ValueError(f"Unknown special struct: {stype}")

    def _write_special_struct(
        self, w: _Writer, names: list[str], nm: dict[str, int], stype: str, val: Any
    ) -> None:
        if stype == "Vector2D":
            w.f32(val["X"]); w.f32(val["Y"])
        elif stype == "Vector":
            w.f32(val["X"]); w.f32(val["Y"]); w.f32(val["Z"])
        elif stype in ("Vector4", "Quat"):
            w.f32(val["X"]); w.f32(val["Y"]); w.f32(val["Z"]); w.f32(val["W"])
        elif stype == "Rotator":
            w.f32(val["Pitch"]); w.f32(val["Yaw"]); w.f32(val["Roll"])
        elif stype == "Color":
            w.u8(val["B"]); w.u8(val["G"]); w.u8(val["R"]); w.u8(val["A"])
        elif stype == "LinearColor":
            w.f32(val["R"]); w.f32(val["B"]); w.f32(val["G"]); w.f32(val["A"])
        elif stype == "IntPoint":
            w.i32(val["X"]); w.i32(val["Y"])
        elif stype == "NavAgentSelector":
            w.u32(val["PackedBits"])
        elif stype == "SoftObjectPath":
            self._write_fname(w, val["AssetPathName"], nm, names)
            w.i32(val["SubPathString"])
        elif stype == "Guid":
            w.raw(bytes.fromhex(val))
        else:
            raise ValueError(f"Unknown special struct: {stype}")

    def _read_prop_value(
        self, r: _Reader, names: list[str], pname: str, ptype: str, psize: int
    ) -> tuple[Any, dict[str, Any]]:
        if ptype == "BoolProperty":
            b = bool(r.u8())
            r.u8()  # tag terminator
            return b, {}
        if ptype == "ByteProperty":
            enum_name = self._read_fname(r, names)
            r.u8()
            if enum_name == _NONE:
                return r.u8(), {"enum": _NONE}
            return self._read_fname(r, names), {"enum": enum_name}
        if ptype == "EnumProperty":
            enum_name = self._read_fname(r, names)
            r.u8()
            return self._read_fname(r, names), {"enum": enum_name}
        if ptype == "IntProperty":
            r.u8()
            return r.i32(), {}
        if ptype == "UInt16Property":
            r.u8()
            return r.u16(), {}
        if ptype == "UInt32Property":
            r.u8()
            return r.u32(), {}
        if ptype == "UInt64Property":
            r.u8()
            return r.u64(), {}
        if ptype == "FloatProperty":
            r.u8()
            return r.f32(), {}
        if ptype == "NameProperty":
            r.u8()
            return self._read_fname(r, names), {}
        if ptype == "StrProperty":
            r.u8()
            slen = r.i32()
            if slen == 0:
                return "", {"utf16": False}
            if slen < 0:
                raw = r.bytes((-slen) * 2)
                return raw.decode("utf-16-le").rstrip("\x00"), {"utf16": True}
            raw = r.bytes(slen)
            return raw.decode("ascii", errors="replace").rstrip("\x00"), {"utf16": False}
        if ptype == "ObjectProperty":
            r.u8()
            return r.i32(), {}
        if ptype == "SoftObjectProperty":
            r.u8()
            return {"AssetPathName": self._read_fname(r, names), "SubPathString": r.i32()}, {}
        if ptype == "StructProperty":
            struct_type = self._read_fname(r, names)
            guid = r.bytes(16)
            r.u8()
            if struct_type in _SPECIAL_STRUCTS:
                val = self._read_special_struct(r, names, struct_type)
                return val, {"struct": struct_type, "guid": guid.hex(), "special": True}
            start = r.pos
            # Try tagged struct read; if size mismatches or fails, keep raw.
            try:
                val, smeta = self._read_props(r, names)
                if r.pos - start == psize:
                    return val, {"struct": struct_type, "guid": guid.hex(), "schema": smeta}
            except Exception:
                pass
            r.pos = start
            raw = r.bytes(psize)
            return raw.hex(), {"struct": struct_type, "guid": guid.hex(), "raw": True}
        if ptype == "ArrayProperty":
            inner_type = self._read_fname(r, names)
            r.u8()
            count = r.u32()
            if inner_type == "StructProperty":
                sa_name = self._read_fname(r, names)
                sa_class = self._read_fname(r, names)
                sa_len = r.u64()
                sa_struct = self._read_fname(r, names)
                sa_guid = r.bytes(16)
                r.u8()
                arr = []
                arr_meta = []
                if sa_struct in _SPECIAL_STRUCTS:
                    for _ in range(count):
                        arr.append(self._read_special_struct(r, names, sa_struct))
                    return arr, {
                        "inner": inner_type,
                        "sa_name": sa_name,
                        "sa_class": sa_class,
                        "sa_struct": sa_struct,
                        "sa_guid": sa_guid.hex(),
                        "special": True,
                    }
                for _ in range(count):
                    v, sm = self._read_props(r, names)
                    arr.append(v)
                    arr_meta.append(sm)
                return arr, {
                    "inner": inner_type,
                    "sa_name": sa_name,
                    "sa_class": sa_class,
                    "sa_struct": sa_struct,
                    "sa_guid": sa_guid.hex(),
                    "schemas": arr_meta,
                }
            arr = []
            for _ in range(count):
                arr.append(self._read_elem(r, names, inner_type))
            return arr, {"inner": inner_type}
        if ptype == "MapProperty":
            key_t = self._read_fname(r, names)
            val_t = self._read_fname(r, names)
            r.u8()
            pad = r.u32()
            count = r.u32()
            entries = []
            for _ in range(count):
                k = self._read_elem(r, names, key_t)
                v = self._read_elem(r, names, val_t)
                entries.append([k, v])
            return entries, {"key": key_t, "val": val_t, "pad": pad}
        if ptype == "SetProperty":
            inner_t = self._read_fname(r, names)
            r.u8()
            pad = r.u32()
            count = r.u32()
            items = [self._read_elem(r, names, inner_t) for _ in range(count)]
            return items, {"inner": inner_t, "pad": pad}
        # Unknown/opaque property: keep raw bytes including tag byte so round-trip is exact.
        tag = r.u8()
        raw = r.bytes(psize)
        return raw.hex(), {"raw": True, "tag": tag}

    def _read_elem(self, r: _Reader, names: list[str], etype: str) -> Any:
        if etype == "IntProperty":
            return r.i32()
        if etype == "UInt16Property":
            return r.u16()
        if etype == "UInt32Property":
            return r.u32()
        if etype == "UInt64Property":
            return r.u64()
        if etype == "FloatProperty":
            return r.f32()
        if etype == "BoolProperty":
            return bool(r.u8())
        if etype == "ByteProperty":
            return r.u8()
        if etype == "NameProperty":
            return self._read_fname(r, names)
        if etype == "EnumProperty":
            return self._read_fname(r, names)
        if etype == "ObjectProperty":
            return r.i32()
        if etype == "StrProperty":
            slen = r.i32()
            if slen == 0:
                return ""
            if slen < 0:
                return r.bytes((-slen) * 2).decode("utf-16-le").rstrip("\x00")
            return r.bytes(slen).decode("ascii", errors="replace").rstrip("\x00")
        if etype == "SoftObjectProperty":
            return {"AssetPathName": self._read_fname(r, names), "SubPathString": r.i32()}
        if etype == "StructProperty":
            v, _ = self._read_props(r, names)
            return v
        raise ValueError(f"Unsupported container element type: {etype}")

    def _write_elem(
        self, w: _Writer, names: list[str], nm: dict[str, int], etype: str, val: Any
    ) -> None:
        if etype == "IntProperty":
            w.i32(val)
        elif etype == "UInt16Property":
            w.u16(val)
        elif etype == "UInt32Property":
            w.u32(val)
        elif etype == "UInt64Property":
            w.u64(val)
        elif etype == "FloatProperty":
            w.f32(val)
        elif etype == "BoolProperty":
            w.u8(1 if val else 0)
        elif etype == "ByteProperty":
            w.u8(val)
        elif etype in ("NameProperty", "EnumProperty"):
            self._write_fname(w, val, nm, names)
        elif etype == "ObjectProperty":
            w.i32(val)
        elif etype == "StrProperty":
            if not val:
                w.i32(0)
            else:
                try:
                    raw = val.encode("ascii") + b"\x00"
                    w.i32(len(raw))
                    w.raw(raw)
                except UnicodeEncodeError:
                    raw = val.encode("utf-16-le") + b"\x00\x00"
                    w.i32(-(len(raw) // 2))
                    w.raw(raw)
        elif etype == "SoftObjectProperty":
            self._write_fname(w, val["AssetPathName"], nm, names)
            w.i32(val["SubPathString"])
        else:
            raise ValueError(f"Unsupported container element type: {etype}")

    def _write_props(
        self,
        w: _Writer,
        names: list[str],
        nm: dict[str, int],
        values: dict[str, Any],
        meta: list[dict[str, Any]],
    ) -> None:
        for entry in meta:
            pname = entry["name"]
            ptype = entry["type"]
            pmeta = entry["meta"]
            val = values[pname]
            self._write_fname(w, pname, nm, names)
            self._write_fname(w, ptype, nm, names)
            if ptype == "BoolProperty":
                w.u64(0)
                w.u8(1 if val else 0)
                w.u8(0)
                continue
            payload = _Writer()
            if pmeta.get("raw") and ptype != "StructProperty":
                w.u64(len(bytes.fromhex(val)))
                w.u8(pmeta["tag"])
                w.raw(bytes.fromhex(val))
                continue
            if ptype == "ByteProperty":
                enum_name = pmeta["enum"]
                if enum_name == _NONE:
                    payload.u8(val)
                    w.u64(len(payload.out))
                    self._write_fname(w, enum_name, nm, names)
                    w.u8(0)
                    w.raw(payload.out)
                else:
                    self._write_fname(payload, val, nm, names)
                    w.u64(len(payload.out))
                    self._write_fname(w, enum_name, nm, names)
                    w.u8(0)
                    w.raw(payload.out)
                continue
            if ptype == "EnumProperty":
                self._write_fname(payload, val, nm, names)
                w.u64(len(payload.out))
                self._write_fname(w, pmeta["enum"], nm, names)
                w.u8(0)
                w.raw(payload.out)
                continue
            if ptype == "IntProperty":
                payload.i32(val)
            elif ptype == "UInt16Property":
                payload.u16(val)
            elif ptype == "UInt32Property":
                payload.u32(val)
            elif ptype == "UInt64Property":
                payload.u64(val)
            elif ptype == "FloatProperty":
                payload.f32(val)
            elif ptype == "NameProperty":
                self._write_fname(payload, val, nm, names)
            elif ptype == "StrProperty":
                if not val:
                    payload.i32(0)
                elif pmeta.get("utf16"):
                    raw = val.encode("utf-16-le") + b"\x00\x00"
                    payload.i32(-(len(raw) // 2))
                    payload.raw(raw)
                else:
                    try:
                        raw = val.encode("ascii") + b"\x00"
                        payload.i32(len(raw))
                        payload.raw(raw)
                    except UnicodeEncodeError:
                        raw = val.encode("utf-16-le") + b"\x00\x00"
                        payload.i32(-(len(raw) // 2))
                        payload.raw(raw)
            elif ptype == "ObjectProperty":
                payload.i32(val)
            elif ptype == "SoftObjectProperty":
                self._write_fname(payload, val["AssetPathName"], nm, names)
                payload.i32(val["SubPathString"])
            elif ptype == "StructProperty":
                struct_type = pmeta["struct"]
                guid = bytes.fromhex(pmeta["guid"])
                if pmeta.get("special"):
                    self._write_special_struct(payload, names, nm, struct_type, val)
                elif pmeta.get("raw"):
                    payload.raw(bytes.fromhex(val))
                else:
                    self._write_props(payload, names, nm, val, pmeta["schema"])
                    self._write_fname(payload, _NONE, nm, names)
                w.u64(len(payload.out))
                self._write_fname(w, struct_type, nm, names)
                w.raw(guid)
                w.u8(0)
                w.raw(payload.out)
                continue
            elif ptype == "ArrayProperty":
                inner_type = pmeta["inner"]
                payload.u32(len(val))
                if inner_type == "StructProperty":
                    inner_body = _Writer()
                    sa_struct = pmeta["sa_struct"]
                    if pmeta.get("special"):
                        for item in val:
                            self._write_special_struct(inner_body, names, nm, sa_struct, item)
                    else:
                        for item, sm in zip(val, pmeta["schemas"]):
                            self._write_props(inner_body, names, nm, item, sm)
                            self._write_fname(inner_body, _NONE, nm, names)
                    self._write_fname(payload, pmeta["sa_name"], nm, names)
                    self._write_fname(payload, pmeta["sa_class"], nm, names)
                    payload.u64(len(inner_body.out))
                    self._write_fname(payload, sa_struct, nm, names)
                    payload.raw(bytes.fromhex(pmeta["sa_guid"]))
                    payload.u8(0)
                    payload.raw(inner_body.out)
                else:
                    for item in val:
                        self._write_elem(payload, names, nm, inner_type, item)
                w.u64(len(payload.out))
                self._write_fname(w, inner_type, nm, names)
                w.u8(0)
                w.raw(payload.out)
                continue
            elif ptype == "MapProperty":
                payload.u32(pmeta["pad"])
                payload.u32(len(val))
                for k, v in val:
                    self._write_elem(payload, names, nm, pmeta["key"], k)
                    self._write_elem(payload, names, nm, pmeta["val"], v)
                w.u64(len(payload.out))
                self._write_fname(w, pmeta["key"], nm, names)
                self._write_fname(w, pmeta["val"], nm, names)
                w.u8(0)
                w.raw(payload.out)
                continue
            elif ptype == "SetProperty":
                payload.u32(pmeta["pad"])
                payload.u32(len(val))
                for item in val:
                    self._write_elem(payload, names, nm, pmeta["inner"], item)
                w.u64(len(payload.out))
                self._write_fname(w, pmeta["inner"], nm, names)
                w.u8(0)
                w.raw(payload.out)
                continue
            else:
                raise ValueError(f"Unsupported property type for write: {ptype}")

            w.u64(len(payload.out))
            w.u8(0)
            w.raw(payload.out)

    # ── Public API: Generic tagged-property asset (AP_*) ──
    def decode_asset(self, data: bytes | bytearray) -> dict[str, Any]:
        """Decode a UE4.27 Zen ActorPlacementInfoAsset (AP_*) or tagged export."""
        hdr = self._parse_header(data)
        names = hdr["names"]
        r = _Reader(data, hdr["serial_start"])
        props, schema = self._read_props(r, names)
        tail = bytes(data[r.pos:])
        return {
            "kind": "asset",
            "header": hdr,
            "props": props,
            "schema": schema,
            "tail": tail,
        }

    def encode_asset(self, doc: dict[str, Any]) -> bytes:
        hdr = doc["header"]
        names = list(hdr["names"])
        nm = {n: i for i, n in enumerate(names)}
        body = _Writer()
        self._write_props(body, names, nm, doc["props"], doc["schema"])
        self._write_fname(body, _NONE, nm, names)
        body.raw(doc["tail"])
        return self._assemble_package(hdr, names, bytes(body.out))

    # ── Public API: DataTable (DT_*) ──
    def decode_datatable(self, data: bytes | bytearray) -> dict[str, Any]:
        """Decode a UE4.27 Zen DataTable into editable JSON-like dict + metadata."""
        hdr = self._parse_header(data)
        names = hdr["names"]
        r = _Reader(data, hdr["serial_start"])
        header_props, header_schema = self._read_props(r, names)
        row_pad = r.u32()  # usually 0
        row_count = r.u32()
        rows: dict[str, dict[str, Any]] = {}
        row_schemas: list[tuple[str, list[dict[str, Any]]]] = []
        for _ in range(row_count):
            rname = self._read_fname(r, names)
            rvals, rmeta = self._read_props(r, names)
            rows[rname] = rvals
            row_schemas.append((rname, rmeta))
        tail = bytes(data[r.pos:])
        return {
            "kind": "datatable",
            "header": hdr,
            "header_props": header_props,
            "header_schema": header_schema,
            "row_pad": row_pad,
            "rows": rows,
            "row_schemas": row_schemas,
            "tail": tail,
        }

    def encode_datatable(self, doc: dict[str, Any]) -> bytes:
        hdr = doc["header"]
        names = list(hdr["names"])
        nm = {n: i for i, n in enumerate(names)}
        body = _Writer()
        self._write_props(body, names, nm, doc["header_props"], doc["header_schema"])
        self._write_fname(body, _NONE, nm, names)
        body.u32(doc["row_pad"])
        body.u32(len(doc["row_schemas"]))
        for rname, rmeta in doc["row_schemas"]:
            self._write_fname(body, rname, nm, names)
            self._write_props(body, names, nm, doc["rows"][rname], rmeta)
            self._write_fname(body, _NONE, nm, names)
        body.raw(doc["tail"])
        return self._assemble_package(hdr, names, bytes(body.out))

    def _assemble_package(self, hdr: dict[str, Any], names: list[str], body: bytes) -> bytes:
        nm_bytes, hash_bytes = _encode_name_entries(names)
        nm_off = 64
        nm_sz = len(nm_bytes)
        hash_off = _align(nm_off + nm_sz, 8)
        hash_pad = b"\x00" * (hash_off - (nm_off + nm_sz))
        hash_sz = len(hash_bytes)
        imp_off = hash_off + hash_sz
        imp_bytes = hdr["imp_bytes"]
        exp_off = imp_off + len(imp_bytes)
        exp_entry = list(hdr["exp_entry"])
        bnd_off = exp_off + 72
        bnd_bytes = hdr["bnd_bytes"]
        graph_off = bnd_off + len(bnd_bytes)
        graph_bytes = hdr["graph_bytes"]
        graph_sz = len(graph_bytes)
        serial_start = graph_off + graph_sz
        # Keep original CookedHeaderSize delta (hdr_sz vs serial_start - 4 or similar)
        delta = hdr["serial_start"] - hdr["cooked_hdr_sz"]
        cooked_hdr_sz = serial_start - delta
        # Update serial size in export entry (exclude trailing package magic/bytes if any)
        size_delta = len(body) - (hdr["serial_sz"])
        exp_entry[1] = hdr["serial_sz"] + size_delta if hdr["serial_sz"] <= len(body) else len(body)
        if exp_entry[0] == hdr["serial_start"]:
            exp_entry[0] = serial_start
        summary = struct.pack(
            "<QQIIIIIIIIIIIi",
            hdr["fm_name"],
            hdr["fm_src"],
            hdr["pkg_flags"],
            cooked_hdr_sz,
            nm_off,
            nm_sz,
            hash_off,
            hash_sz,
            imp_off,
            exp_off,
            bnd_off,
            graph_off,
            graph_sz,
            0,
        )
        exp_bytes = struct.pack("<QQQQQQQQQ", *exp_entry)
        return (
            summary
            + nm_bytes
            + hash_pad
            + hash_bytes
            + imp_bytes
            + exp_bytes
            + bnd_bytes
            + graph_bytes
            + body
        )
