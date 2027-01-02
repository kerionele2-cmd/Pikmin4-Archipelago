"""Crisp anti-aliased map marker icons + optional on-demand local RomFS icon decoding.

No copyrighted game assets are bundled into the repository or launcher executable.
When a local Pikmin 4 RomFS path is configured, official Onion / Treasure / Enemy icons
are decoded read-only on demand and cached strictly inside ``build/tracker-maps/icons/``.
"""
from __future__ import annotations

import json
from pathlib import Path
import struct

try:
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover - Pillow is optional in headless tests
    Image = None
    ImageDraw = None

ONION_ASSET_CODES = {
    "red": "ONYONCARRYRED",
    "yellow": "ONYONCARRYYELLOW",
    "blue": "ONYONCARRYBLUE",
    "ice": "ONYONCARRYICE",
    "rock": "ONYONCARRYSTONE",
    "wing": "ONYONCARRYPINK",
    "white": "ONYONCARRYWHITE",
    "purple": "ONYONCARRYPURPLE",
}

ONION_COLORS = {
    "red": "#ff5c5c",
    "yellow": "#ffd43b",
    "blue": "#339af0",
    "ice": "#74c0fc",
    "rock": "#868e96",
    "wing": "#f783ac",
    "white": "#f1f3f5",
    "purple": "#b197fc",
    "flarlic": "#fab005",
}


def _hex_rgba(hx: str, a: int = 255) -> tuple[int, int, int, int]:
    h = hx.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def _new_ss(size: int, scale: int = 2):
    px = size * scale
    img = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img), px


def _finish(img, size: int):
    return img.resize((size, size), Image.LANCZOS)


def render_cave_icon(subtype: str, ring_color: str = "#0d141c", size: int = 22):
    """Dome-shaped cave lid medallion with doorway arch and lock/unlock outer ring."""
    img, d, px = _new_ss(size)
    fill = _hex_rgba({"blue": "#2b8ae6", "gray": "#7b8794", "orange": "#f78328"}.get(subtype, "#2b8ae6"))
    hi = _hex_rgba({"blue": "#74c0fc", "gray": "#cbd2d9", "orange": "#ffc078"}.get(subtype, "#74c0fc"), 210)
    ring = _hex_rgba(ring_color)
    pad = 2
    # Drop shadow
    d.ellipse((pad, pad + 2, px - pad, px - pad + 2), fill=(0, 0, 0, 120))
    # Outer key-status ring
    d.ellipse((pad, pad, px - pad, px - pad), fill=ring)
    # Inner dome body
    ip = 6
    d.ellipse((ip, ip, px - ip, px - ip), fill=fill)
    # Subtle top specular arc
    d.arc((ip + 3, ip + 2, px - ip - 3, px - ip - 6), start=200, end=340, fill=hi, width=2)
    # Recessed cave entrance arch
    aw = px * 0.22
    cx = px / 2
    ay0 = px * 0.36
    ay1 = px * 0.78
    d.rounded_rectangle((cx - aw, ay0, cx + aw, ay1), radius=int(aw), fill=(16, 22, 30, 245))
    # Subtle inner ground lip
    d.rectangle((cx - aw - 2, ay1 - 3, cx + aw + 2, ay1 + 1), fill=(255, 255, 255, 110))
    return _finish(img, size)


def render_gate_icon(subtype: str, size: int = 20):
    """Chamfered diamond gate badge with crisp elemental glyph."""
    img, d, px = _new_ss(size)
    pal = {
        "electric": ("#ffd43b", "#fff3bf", "#2b2100"),
        "ice": ("#4dabf7", "#d0ebff", "#072c4a"),
        "bomb": ("#ff6b6b", "#ffc9c9", "#420b0b"),
        "crystal": ("#ced4da", "#f8f9fa", "#212529"),
        "dirt": ("#c69c6d", "#e8cba8", "#3b2310"),
    }
    fill_h, hi_h, fg_h = pal.get(subtype, ("#adb5bd", "#e9ecef", "#111111"))
    c = px / 2
    r = px * 0.44
    pts_sh = [(c, c - r + 2), (c + r, c + 2), (c, c + r + 2), (c - r, c + 2)]
    pts = [(c, c - r), (c + r, c), (c, c + r), (c - r, c)]
    d.polygon(pts_sh, fill=(0, 0, 0, 120))
    d.polygon(pts, fill=_hex_rgba(fill_h), outline=(13, 20, 28, 255), width=3)
    ri = r * 0.72
    d.polygon([(c, c - ri), (c + ri, c), (c, c + ri), (c - ri, c)], outline=_hex_rgba(hi_h, 150), width=2)
    fg = _hex_rgba(fg_h)
    if subtype == "electric":
        bolt = [(c + 2, c - 9), (c - 6, c + 1), (c, c + 1), (c - 2, c + 9), (c + 6, c - 1), (c, c - 1)]
        d.polygon(bolt, fill=fg)
    elif subtype == "ice":
        for dx, dy in ((0, -7), (6, -4), (6, 4)):
            d.line((c - dx, c - dy, c + dx, c + dy), fill=fg, width=3)
    elif subtype == "bomb":
        d.ellipse((c - 6, c - 4, c + 6, c + 8), fill=fg)
        d.line((c + 2, c - 4, c + 6, c - 9), fill=fg, width=2)
        d.ellipse((c + 4, c - 11, c + 9, c - 6), fill=(255, 224, 102, 255))
    elif subtype == "crystal":
        gem = [(c, c - 8), (c + 6, c - 1), (c, c + 8), (c - 6, c - 1)]
        d.polygon(gem, fill=_hex_rgba("#74c0fc"), outline=fg, width=2)
    else:
        for yy in (-4, 0, 4):
            d.line((c - 6, c + yy, c + 6, c + yy), fill=fg, width=2)
    return _finish(img, size)


def render_prop_icon(kind: str, size: int = 18):
    """Shaded miniature icons for bridges, walls, pots, drains, poison, bags, jelly, geysers, materials."""
    img, d, px = _new_ss(size)
    c = px / 2
    if kind == "bridge":
        d.rounded_rectangle((4, 11, px - 4, px - 7), radius=4, fill=(0, 0, 0, 110))
        d.rounded_rectangle((4, 9, px - 4, px - 9), radius=4, fill=_hex_rgba("#f0b429"), outline=(32, 24, 6, 255), width=2)
        for xx in range(10, px - 8, 6):
            d.line((xx, 10, xx, px - 10), fill=(92, 62, 12, 210), width=2)
    elif kind == "wall":
        d.rounded_rectangle((6, 6, px - 6, px - 6), radius=3, fill=_hex_rgba("#d98b5f"), outline=(42, 22, 12, 255), width=2)
        d.line((6, c, px - 6, c), fill=(72, 38, 18, 200), width=2)
        d.line((c, 6, c, c), fill=(72, 38, 18, 200), width=2)
        d.line((c - 4, c, c - 4, px - 6), fill=(72, 38, 18, 200), width=2)
    elif kind == "pot":
        # Terracotta ceramic jar with rim
        d.ellipse((9, 12, px - 9, px - 5), fill=(0, 0, 0, 110))
        d.ellipse((8, 11, px - 8, px - 6), fill=_hex_rgba("#e08e5a"), outline=(62, 30, 14, 255), width=2)
        d.ellipse((11, 13, 17, 21), fill=(255, 222, 188, 160))
        d.rounded_rectangle((11, 6, px - 11, 13), radius=3, fill=_hex_rgba("#c97340"), outline=(62, 30, 14, 255), width=2)
    elif kind == "drain":
        d.ellipse((6, 6, px - 6, px - 6), fill=_hex_rgba("#1c7ed6"), outline=(220, 240, 255, 240), width=2)
        d.arc((11, 11, px - 11, px - 11), start=0, end=270, fill=(255, 255, 255, 230), width=2)
    elif kind == "poison":
        for ox, oy, r in ((-7, 3, 9), (7, 3, 9), (0, -5, 10)):
            d.ellipse((c + ox - r, c + oy - r, c + ox + r, c + oy + r), fill=_hex_rgba("#ae3ec9"), outline=(32, 8, 42, 240), width=2)
        d.ellipse((c - 4, c - 9, c + 2, c - 3), fill=(238, 190, 250, 215))
    elif kind == "bag":
        d.rounded_rectangle((7, 7, px - 7, px - 7), radius=4, fill=_hex_rgba("#f1e4c8"), outline=(48, 36, 18, 255), width=2)
        d.line((7, 13, px - 7, 13), fill=(150, 118, 72, 220), width=2)
    elif kind == "material":
        pts = [(c, 6), (px - 7, px - 8), (7, px - 8)]
        d.polygon(pts, fill=_hex_rgba("#74c0fc"), outline=(10, 52, 84, 255), width=2)
        d.polygon([(c, 9), (c + 5, px - 10), (c - 3, px - 10)], fill=(210, 240, 255, 210))
    elif kind == "jelly":
        d.ellipse((7, 8, px - 7, px - 6), fill=_hex_rgba("#22b8cf", 225), outline=(10, 74, 88, 255), width=2)
        d.ellipse((11, 12, 17, 18), fill=(220, 250, 255, 200))
    elif kind == "geyser":
        d.ellipse((7, 7, px - 7, px - 7), fill=_hex_rgba("#3bc9db"), outline=(255, 255, 255, 235), width=2)
        d.ellipse((c - 3, c - 3, c + 3, c + 3), fill=(255, 255, 255, 240))
    else:
        d.ellipse((8, 8, px - 8, px - 8), fill=_hex_rgba("#adb5bd"), outline=(13, 20, 28, 255), width=2)
    return _finish(img, size)


def render_onion_fallback(subtype: str, size: int = 22):
    """Botanical circular Onion badge fallback when local RomFS icon isn't available."""
    img, d, px = _new_ss(size)
    col = _hex_rgba(ONION_COLORS.get(subtype, "#ffe066"))
    d.ellipse((2, 4, px - 2, px - 0), fill=(0, 0, 0, 120))
    d.ellipse((2, 2, px - 2, px - 2), fill=(18, 26, 36, 245), outline=col, width=3)
    d.ellipse((9, 11, px - 9, px - 7), fill=col)
    d.polygon([(px / 2, 5), (px / 2 - 6, 13), (px / 2 + 6, 13)], fill=_hex_rgba("#8ce99a"))
    return _finish(img, size)


def render_check_pin(state: str, highlighted: bool = False, size: int = 16):
    """Soft-shadowed circular check pin for accessible / blocked / done checks."""
    img, d, px = _new_ss(size)
    colors = {
        "accessible": ("#40c057", "#8ce99a"),
        "blocked": ("#fa5252", "#ffa8a8"),
        "done": ("#495057", "#868e96"),
    }
    fill_h, hi_h = colors.get(state, ("#ced4da", "#f8f9fa"))
    pad = 4 if not highlighted else 2
    # Shadow
    d.ellipse((pad, pad + 2, px - pad, px - pad + 2), fill=(0, 0, 0, 135))
    # Halo when hovered/selected
    if highlighted:
        d.ellipse((1, 1, px - 1, px - 1), outline=(255, 255, 255, 240), width=3)
    d.ellipse((pad, pad, px - pad, px - pad), fill=_hex_rgba(fill_h), outline=(13, 20, 28, 255), width=2)
    # Specular dot
    r = max(2, (px - 2 * pad) // 5)
    d.ellipse((pad + 3, pad + 2, pad + 3 + r * 2, pad + 2 + r * 2), fill=_hex_rgba(hi_h, 210))
    return _finish(img, size)


class MapIconLibrary:
    """Lazy cache of crisp custom landmark/pin sprites plus local RomFS game icons."""

    def __init__(self, radar_maps, cache_dir: Path, treasure_meta_path: Path | None = None):
        self.radar_maps = radar_maps
        self.cache_dir = Path(cache_dir) / "icons"
        self._pil_cache: dict[tuple, object] = {}
        self._tk_cache: dict[tuple, object] = {}
        self._treasure_by_name: dict[str, tuple[str, dict]] = {}
        if treasure_meta_path and Path(treasure_meta_path).is_file():
            try:
                data = json.loads(Path(treasure_meta_path).read_text(encoding="utf-8"))
                codes = data.get("codes") or {}
                for code, info in codes.items():
                    for key in ("name_en", "name_es"):
                        nm = str(info.get(key) or "").strip()
                        if nm:
                            self._treasure_by_name[nm.lower()] = (code, info)
            except (OSError, ValueError):
                pass

    def lookup_treasure(self, location_name: str) -> tuple[str, dict] | None:
        low = str(location_name or "").lower()
        for nm, payload in self._treasure_by_name.items():
            if nm and nm in low:
                return payload
        return None

    def _decode_romfs_icon(self, romfs_path: str, rel_asset: str, cache_name: str, size: int):
        if Image is None or not romfs_path:
            return None
        key = ("romfs", rel_asset, size)
        if key in self._pil_cache:
            return self._pil_cache[key]
        romfs = Path(romfs_path)
        if not romfs.is_dir():
            return None
        png_path = self.cache_dir / f"{cache_name}_{size}.png"
        if png_path.is_file():
            try:
                im = Image.open(png_path).convert("RGBA")
                self._pil_cache[key] = im
                return im
            except OSError:
                pass
        try:
            self.radar_maps._reset_for_romfs(romfs)
            store = self.radar_maps._ensure_store(romfs)
            if rel_asset not in store.files:
                self._pil_cache[key] = None
                return None
            raw_im = self.radar_maps._decode_texture(romfs, rel_asset, max_size=256).convert("RGBA")
            im = raw_im.resize((size, size), Image.LANCZOS)
            self._pil_cache[key] = im
            try:
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                im.save(png_path)
            except OSError:
                pass
            return im
        except (OSError, ValueError, KeyError, struct.error):
            self._pil_cache[key] = None
            return None

    def get_onion_pil(self, romfs_path: str, subtype: str, size: int = 24, framed: bool = True):
        if Image is None:
            return None
        key = ("onion", subtype, size, framed, bool(romfs_path))
        if key in self._pil_cache:
            return self._pil_cache[key]
        code = ONION_ASSET_CODES.get(subtype)
        raw = None
        if code and romfs_path:
            rel = f"UI/Common/Icon/Sourceimages/Onyon/T_ui_Icon_Onyon_{code}_D.uasset"
            raw = self._decode_romfs_icon(romfs_path, rel, f"onion_{subtype}", size - 6 if framed else size)
        if raw is None:
            im = render_onion_fallback(subtype, size)
            self._pil_cache[key] = im
            return im
        if not framed:
            self._pil_cache[key] = raw
            return raw
        img, d, px = _new_ss(size)
        col = _hex_rgba(ONION_COLORS.get(subtype, "#ffe066"))
        d.ellipse((1, 3, px - 1, px - 1), fill=(0, 0, 0, 125))
        d.ellipse((1, 1, px - 1, px - 2), fill=(15, 23, 33, 240), outline=col, width=3)
        base = _finish(img, size)
        base.alpha_composite(raw, ((size - raw.width) // 2, (size - raw.height) // 2))
        self._pil_cache[key] = base
        return base

    def get_treasure_pil(self, romfs_path: str, code: str, size: int = 44):
        if not code:
            return None
        rel = f"UI/Common/Icon/Sourceimages/Otakara/T_ui_Icon_Otakara_{code}_D.uasset"
        return self._decode_romfs_icon(romfs_path, rel, f"ota_{code}", size)

    def get_enemy_pil(self, romfs_path: str, code: str, size: int = 44):
        if not code:
            return None
        rel = f"UI/Common/Icon/Sourceimages/Gensei/T_ui_Icon_Gensei_{code.upper()}_D.uasset"
        return self._decode_romfs_icon(romfs_path, rel, f"gensei_{code.upper()}", size)

    def get_tk(self, key: tuple, pil_factory):
        """Return cached ImageTk.PhotoImage for Canvas rendering."""
        if key in self._tk_cache:
            return self._tk_cache[key]
        if Image is None:
            return None
        from PIL import ImageTk
        im = pil_factory()
        if im is None:
            return None
        ph = ImageTk.PhotoImage(im)
        self._tk_cache[key] = ph
        return ph

    def cave_tk(self, subtype: str, ring_color: str, size: int = 22):
        return self.get_tk(("cave", subtype, ring_color, size), lambda: render_cave_icon(subtype, ring_color, size))

    def gate_tk(self, subtype: str, size: int = 20):
        return self.get_tk(("gate", subtype, size), lambda: render_gate_icon(subtype, size))

    def prop_tk(self, kind: str, size: int = 18):
        return self.get_tk(("prop", kind, size), lambda: render_prop_icon(kind, size))

    def onion_tk(self, romfs_path: str, subtype: str, size: int = 24, framed: bool = True):
        return self.get_tk(("onion_tk", bool(romfs_path), subtype, size, framed),
                           lambda: self.get_onion_pil(romfs_path, subtype, size, framed=framed))

    def pin_tk(self, state: str, highlighted: bool = False, size: int = 16):
        return self.get_tk(("pin", state, highlighted, size), lambda: render_check_pin(state, highlighted, size))
