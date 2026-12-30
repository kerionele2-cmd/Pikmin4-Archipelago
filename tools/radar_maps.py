"""Local on-demand radar map extractor from the player's own Pikmin 4 v2.0.0 RomFS.

Decodes inline PF_DXT5 / PF_DXT1 textures referenced by Core/UI/DT_UIRadarTextureParameter.uasset
and caches PNGs strictly inside the local cache folder (build/tracker-maps/). No game assets are
ever bundled into the repository or launcher executable.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import struct

try:
    from PIL import Image
except ImportError:  # pragma: no cover - Pillow is optional in headless tests
    Image = None

try:
    from tools.p4_iostore import Store
    from tools.p4_maps import Codec
except ImportError:
    from p4_iostore import Store
    from p4_maps import Codec

RADAR_TABLE = "Core/UI/DT_UIRadarTextureParameter.uasset"
_CAVE_RE = re.compile(r"(Cave[A-Za-z]*\d+_F\d+)")
_AREA_RE = re.compile(r"(Area\d{3})")


def extract_scene_code(label: str) -> str | None:
    """Extract the DT_UIRadarTextureParameter scene key from a Tracker map label."""
    text = str(label or "")
    m = _CAVE_RE.search(text)
    if m:
        return m.group(1)
    m = _AREA_RE.search(text)
    if m:
        return m.group(1)
    return None


def world_to_radar_uv(x: float, y: float, capture_size: float,
                      offset_x: float = 0.0, offset_y: float = 0.0) -> tuple[float, float]:
    """Map Unreal world (x, y) to normalized radar texture coordinates (u, v) in [0, 1].

    Verified across all 6 main surface areas (Area001..Area010):
      +X (Unreal North) points UP on the radar texture (-v)
      +Y (Unreal East)  points RIGHT on the radar texture (+u)
    """
    cs = float(capture_size)
    u = 0.5 + (float(y) - float(offset_y)) / cs
    v = 0.5 - (float(x) - float(offset_x)) / cs
    return u, v


class RadarMapProvider:
    """Lazy, cached loader for radar map backgrounds extracted from a local read-only RomFS."""

    def __init__(self, cache_dir: Path):
        self.cache_dir = Path(cache_dir)
        self._romfs: str = ""
        self._store: Store | None = None
        self._meta: dict[str, dict] | None = None
        self._images: dict[str, tuple[object, float, float, float, str] | None] = {}

    def _reset_for_romfs(self, romfs: Path) -> None:
        resolved = str(romfs.resolve())
        if resolved != self._romfs:
            self._romfs = resolved
            self._store = None
            self._meta = None
            self._images.clear()

    def _ensure_meta(self, romfs: Path) -> dict[str, dict]:
        if self._meta is not None:
            return self._meta
        meta_path = self.cache_dir / "meta.json"
        if meta_path.is_file():
            try:
                saved = json.loads(meta_path.read_text(encoding="utf-8"))
                if isinstance(saved, dict) and saved.get("romfs") == self._romfs and isinstance(saved.get("scenes"), dict):
                    self._meta = saved["scenes"]
                    return self._meta
            except (OSError, ValueError):
                pass
        store = self._ensure_store(romfs)
        codec = Codec(store)
        dec = codec.decode(RADAR_TABLE, store.read(store.files[RADAR_TABLE]))
        rows = dec["Content"][1]["Rows"]
        scenes: dict[str, dict] = {}
        for key, row in rows.items():
            tex = row.get("Texture") or {}
            ap = str(tex.get("AssetPathName") or "")
            if not ap.startswith("/Game/Carrot4/"):
                continue
            rel = ap[len("/Game/Carrot4/"):].split(".")[0] + ".uasset"
            if rel not in store.files:
                continue
            off = row.get("PositionOffset") or {}
            scenes[str(key)] = {
                "asset": rel,
                "capture_size": float(row.get("CaptureSize") or 12000.0),
                "offset_x": float(off.get("X") or 0.0),
                "offset_y": float(off.get("Y") or 0.0),
            }
        self._meta = scenes
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            meta_path.write_text(
                json.dumps({"romfs": self._romfs, "scenes": scenes}, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError:
            pass
        return scenes

    def _ensure_store(self, romfs: Path) -> Store:
        if self._store is None:
            self._store = Store(romfs)
        return self._store

    def _decode_texture(self, romfs: Path, rel_asset: str, max_size: int = 1024):
        store = self._ensure_store(romfs)
        raw = bytes(store.read(store.files[rel_asset]))
        w, h = struct.unpack_from("<ii", raw, len(raw) - 24)
        is_dxt1 = b"PF_DXT1" in raw[:400]
        bsize = (w * h) // (2 if is_dxt1 else 1)
        pos = raw.find(struct.pack("<ii", bsize, bsize))
        if pos < 0 or w <= 0 or h <= 0 or pos + 16 + bsize > len(raw):
            raise ValueError(f"Unsupported radar texture layout: {rel_asset}")
        px_off = pos + 16
        fmt_arg = 1 if is_dxt1 else 3  # Pillow bcn: 1 = DXT1/BC1, 3 = DXT5/BC3
        img = Image.frombytes("RGBA", (w, h), raw[px_off:px_off + bsize], "bcn", fmt_arg)
        if max(w, h) > max_size:
            scale = max_size / max(w, h)
            img = img.resize((max(1, int(round(w * scale))), max(1, int(round(h * scale)))), Image.LANCZOS)
        return img

    def get(self, romfs_path: str | Path, map_label: str, max_size: int = 1024):
        """Return (PIL.Image, capture_size, offset_x, offset_y, scene) or None."""
        if Image is None or not romfs_path:
            return None
        romfs = Path(romfs_path)
        if not romfs.is_dir():
            return None
        scene = extract_scene_code(map_label)
        if not scene:
            return None
        self._reset_for_romfs(romfs)
        if scene in self._images:
            return self._images[scene]
        try:
            scenes = self._ensure_meta(romfs)
            info = scenes.get(scene)
            if not info:
                self._images[scene] = None
                return None
            png_path = self.cache_dir / f"{scene}.png"
            if png_path.is_file():
                img = Image.open(png_path).convert("RGBA")
            else:
                img = self._decode_texture(romfs, info["asset"], max_size=max_size)
                try:
                    self.cache_dir.mkdir(parents=True, exist_ok=True)
                    img.save(png_path)
                except OSError:
                    pass
            result = (img, info["capture_size"], info["offset_x"], info["offset_y"], scene)
            self._images[scene] = result
            return result
        except (OSError, ValueError, KeyError, struct.error):
            self._images[scene] = None
            return None
