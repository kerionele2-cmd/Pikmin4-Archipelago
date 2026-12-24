"""Generate Pikmin 4 in-game button prompt atlases (PS5, PS4, Xbox) from the read-only RomFS.

Patches UI/Font/T_ui_Font_PictureIcon_D.uasset (1024x1024, PF_DXT5, 1 mip, no .ubulk)
using pure Python + Pillow so no external texture tools are required.
"""
from __future__ import annotations

import math
from pathlib import Path
import struct

from PIL import Image, ImageDraw, ImageFont

ASSET_PATH = "UI/Font/T_ui_Font_PictureIcon_D.uasset"
DXT5_OFFSET = 899
ATLAS_W = 1024
ATLAS_H = 1024
DXT5_BYTES = (ATLAS_W // 4) * (ATLAS_H // 4) * 16  # 1,048,576

VALID_STYLES = ("nintendo", "ps5", "ps4", "xbox")

# Colors matching Pikmin 4's flat UI icon palette
P1_BG = (217, 244, 255, 255)
P1_FG = (23, 58, 72, 255)
P2_BG = (255, 217, 234, 255)
P2_FG = (74, 29, 53, 255)
ACT_BG = (79, 224, 255, 255)
ACT_FG = (23, 58, 72, 255)
HI_BG = (255, 255, 255, 255)
HI_FG = (245, 138, 31, 255)

# Authentic button accent colors for PS4 / Xbox face buttons
PS4_FACE = {
    "A": (235, 76, 86, 255),    # Circle (red)
    "B": (88, 146, 255, 255),   # Cross (blue)
    "X": (62, 200, 152, 255),   # Triangle (green)
    "Y": (232, 118, 198, 255),  # Square (pink)
}
XBOX_FACE = {
    "A": (230, 72, 72, 255),    # Xbox B (red)
    "B": (76, 196, 84, 255),    # Xbox A (green)
    "X": (244, 196, 48, 255),   # Xbox Y (yellow)
    "Y": (64, 156, 244, 255),   # Xbox X (blue)
}

# Exact bounding boxes (x0, y0, x1, y1) inside T_ui_Font_PictureIcon_D.uasset
# Format: (role, variant, (x0, y0, x1, y1))
ICON_SLOTS = [
    # Face buttons: A (right), B (bottom), X (top), Y (left)
    ("A", "p1", (802, 415, 862, 475)),
    ("A", "p2", (725, 495, 785, 555)),
    ("B", "p1", (737, 435, 797, 495)),
    ("B", "p2", (644, 504, 704, 564)),
    ("X", "p1", (868, 415, 928, 475)),
    ("X", "p2", (558, 508, 618, 568)),
    ("Y", "p1", (658, 444, 718, 504)),
    ("Y", "p2", (479, 571, 539, 631)),
    ("Y", "hi", (544, 571, 604, 631)),
    # Shoulder buttons: L / R (top pill, flat bottom)
    ("L", "p1", (323, 121, 381, 179)),
    ("L", "act", (478, 121, 536, 179)),
    ("L", "p2", (682, 151, 740, 209)),
    ("R", "p1", (398, 121, 456, 179)),
    ("R", "act", (608, 151, 666, 209)),
    ("R", "p2", (324, 189, 382, 247)),
    # Triggers: ZL / ZR
    ("ZL", "p1", (805, 293, 863, 351)),
    ("ZL", "act", (669, 370, 727, 428)),
    ("ZL", "p2", (588, 378, 646, 436)),
    ("ZR", "p1", (738, 312, 796, 370)),
    ("ZR", "act", (871, 293, 929, 351)),
    ("ZR", "p2", (510, 434, 568, 492)),
    # Menu buttons: + / -
    ("PLUS", "p1", (544, 644, 602, 702)),
    ("PLUS", "p2", (268, 761, 326, 819)),
    ("MINUS", "p1", (473, 701, 531, 759)),
    ("MINUS", "p2", (200, 786, 258, 844)),
]


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in (
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    ):
        if Path(candidate).is_file():
            try:
                return ImageFont.truetype(candidate, size=size)
            except OSError:
                pass
    return ImageFont.load_default()


def _rgb565_to_rgb(c: int) -> tuple[int, int, int]:
    return (
        ((c >> 11) & 31) * 255 // 31,
        ((c >> 5) & 63) * 255 // 63,
        (c & 31) * 255 // 31,
    )


def _rgb_to_rgb565(r: int, g: int, b: int) -> int:
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


def decode_dxt5(raw_uasset: bytes) -> Image.Image:
    """Decode the 1024x1024 DXT5 payload from T_ui_Font_PictureIcon_D.uasset."""
    img = Image.new("RGBA", (ATLAS_W, ATLAS_H), (0, 0, 0, 0))
    px = img.load()
    bw, bh = ATLAS_W // 4, ATLAS_H // 4
    for by in range(bh):
        for bx in range(bw):
            bo = DXT5_OFFSET + (by * bw + bx) * 16
            a0, a1 = raw_uasset[bo], raw_uasset[bo + 1]
            abits = int.from_bytes(raw_uasset[bo + 2:bo + 8], "little")
            if a0 > a1:
                ap = (
                    a0, a1,
                    (6 * a0 + a1) // 7, (5 * a0 + 2 * a1) // 7,
                    (4 * a0 + 3 * a1) // 7, (3 * a0 + 4 * a1) // 7,
                    (2 * a0 + 5 * a1) // 7, (a0 + 6 * a1) // 7,
                )
            else:
                ap = (
                    a0, a1,
                    (4 * a0 + a1) // 5, (3 * a0 + 2 * a1) // 5,
                    (2 * a0 + 3 * a1) // 5, (a0 + 4 * a1) // 5,
                    0, 255,
                )
            c0, c1, cbits = struct.unpack_from("<HHI", raw_uasset, bo + 8)
            r0, g0, b0 = _rgb565_to_rgb(c0)
            r1, g1, b1 = _rgb565_to_rgb(c1)
            cp = (
                (r0, g0, b0),
                (r1, g1, b1),
                ((2 * r0 + r1) // 3, (2 * g0 + g1) // 3, (2 * b0 + b1) // 3),
                ((r0 + 2 * r1) // 3, (g0 + 2 * g1) // 3, (b0 + 2 * b1) // 3),
            )
            for py in range(4):
                row_y = by * 4 + py
                for px_ in range(4):
                    i = py * 4 + px_
                    a = ap[(abits >> (3 * i)) & 7]
                    rgb = cp[(cbits >> (2 * i)) & 3]
                    px[bx * 4 + px_, row_y] = (rgb[0], rgb[1], rgb[2], a)
    return img


def _encode_dxt5_block(pixels: list[tuple[int, int, int, int]]) -> bytes:
    # Alpha block
    alphas = [p[3] for p in pixels]
    a_min, a_max = min(alphas), max(alphas)
    if a_min == a_max:
        alpha_block = bytes((a_max, a_min)) + b"\x00" * 6
    else:
        a0, a1 = a_max, a_min
        pal = [
            a0, a1,
            (6 * a0 + a1) // 7, (5 * a0 + 2 * a1) // 7,
            (4 * a0 + 3 * a1) // 7, (3 * a0 + 4 * a1) // 7,
            (2 * a0 + 5 * a1) // 7, (a0 + 6 * a1) // 7,
        ]
        abits = 0
        for i, a in enumerate(alphas):
            best = min(range(8), key=lambda k: abs(pal[k] - a))
            abits |= best << (3 * i)
        alpha_block = bytes((a0, a1)) + abits.to_bytes(6, "little")

    # Color block (pick endpoints with max luminance/channel spread)
    opaque = [p[:3] for p in pixels if p[3] > 8] or [p[:3] for p in pixels]
    # Use bounding box corners in RGB space, snapped along the dominant axis
    rmin = min(p[0] for p in opaque)
    rmax = max(p[0] for p in opaque)
    gmin = min(p[1] for p in opaque)
    gmax = max(p[1] for p in opaque)
    bmin = min(p[2] for p in opaque)
    bmax = max(p[2] for p in opaque)
    if rmax == rmin and gmax == gmin and bmax == bmin:
        c = _rgb_to_rgb565(rmin, gmin, bmin)
        return alpha_block + struct.pack("<HHI", c, c, 0)

    # Pick furthest pair among opaque pixels
    p_lo = min(opaque, key=lambda p: p[0] * 3 + p[1] * 6 + p[2])
    p_hi = max(opaque, key=lambda p: p[0] * 3 + p[1] * 6 + p[2])
    c0 = _rgb_to_rgb565(*p_hi)
    c1 = _rgb_to_rgb565(*p_lo)
    if c0 < c1:
        c0, c1 = c1, c0
    if c0 == c1:
        return alpha_block + struct.pack("<HHI", c0, c1, 0)
    r0, g0, b0 = _rgb565_to_rgb(c0)
    r1, g1, b1 = _rgb565_to_rgb(c1)
    cp = (
        (r0, g0, b0),
        (r1, g1, b1),
        ((2 * r0 + r1) // 3, (2 * g0 + g1) // 3, (2 * b0 + b1) // 3),
        ((r0 + 2 * r1) // 3, (g0 + 2 * g1) // 3, (b0 + 2 * b1) // 3),
    )
    cbits = 0
    for i, p in enumerate(pixels):
        r, g, b, _ = p
        best = min(
            range(4),
            key=lambda k: (cp[k][0] - r) ** 2 + (cp[k][1] - g) ** 2 + (cp[k][2] - b) ** 2,
        )
        cbits |= best << (2 * i)
    return alpha_block + struct.pack("<HHI", c0, c1, cbits)


def encode_dxt5_blocks(raw_uasset: bytes, img: Image.Image, dirty_boxes: list[tuple[int, int, int, int]]) -> bytes:
    """Re-encode only the 4x4 DXT5 blocks touched by dirty_boxes into raw_uasset."""
    out = bytearray(raw_uasset)
    px = img.load()
    bw = ATLAS_W // 4
    seen: set[tuple[int, int]] = set()
    for x0, y0, x1, y1 in dirty_boxes:
        bx0 = max(0, x0 // 4)
        by0 = max(0, y0 // 4)
        bx1 = min(bw - 1, (x1 + 3) // 4)
        by1 = min(ATLAS_H // 4 - 1, (y1 + 3) // 4)
        for by in range(by0, by1 + 1):
            for bx in range(bx0, bx1 + 1):
                if (bx, by) in seen:
                    continue
                seen.add((bx, by))
                block_px = [
                    px[bx * 4 + px_, by * 4 + py]
                    for py in range(4)
                    for px_ in range(4)
                ]
                bo = DXT5_OFFSET + (by * bw + bx) * 16
                out[bo:bo + 16] = _encode_dxt5_block(block_px)
    return bytes(out)


def _palette(variant: str) -> tuple[tuple[int, int, int, int], tuple[int, int, int, int]]:
    if variant == "p2":
        return P2_BG, P2_FG
    if variant == "act":
        return ACT_BG, ACT_FG
    if variant == "hi":
        return HI_BG, HI_FG
    return P1_BG, P1_FG


def _draw_centered_text(draw: ImageDraw.ImageDraw, cx: float, cy: float, text: str, font, color):
    box = draw.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    draw.text((cx - tw / 2 - box[0], cy - th / 2 - box[1]), text, font=font, fill=color)


def _render_icon(style: str, role: str, variant: str, size: tuple[int, int]) -> Image.Image:
    # Draw at 4x supersampling for silky smooth anti-aliased edges
    ss = 4
    w, h = size[0] * ss, size[1] * ss
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bg, fg = _palette(variant)
    cx, cy = w / 2, h / 2
    pad = int(2 * ss)

    # Background shape
    if role in ("A", "B", "X", "Y", "PLUS", "MINUS"):
        d.ellipse([pad, pad, w - pad, h - pad], fill=bg)
    elif role in ("L", "R"):
        d.rounded_rectangle([pad, pad, w - pad, h - pad], radius=int(14 * ss), fill=bg)
    else:  # ZL / ZR
        d.rounded_rectangle([pad, pad, w - pad, h - pad], radius=int(16 * ss), fill=bg)

    # Accent color for face glyphs in PS4 / Xbox
    glyph_color = fg
    if role in ("A", "B", "X", "Y") and variant != "hi":
        if style == "ps4":
            glyph_color = PS4_FACE[role]
        elif style == "xbox":
            glyph_color = XBOX_FACE[role]

    stroke = max(3, int(5.5 * ss))
    r_in = min(w, h) * 0.255

    if role in ("A", "B", "X", "Y"):
        if style in ("ps5", "ps4"):
            if role == "A":  # Circle
                d.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], outline=glyph_color, width=stroke)
            elif role == "B":  # Cross
                d.line([(cx - r_in, cy - r_in), (cx + r_in, cy + r_in)], fill=glyph_color, width=stroke)
                d.line([(cx + r_in, cy - r_in), (cx - r_in, cy + r_in)], fill=glyph_color, width=stroke)
            elif role == "X":  # Triangle
                pts = [
                    (cx, cy - r_in * 1.05),
                    (cx - r_in * 1.08, cy + r_in * 0.85),
                    (cx + r_in * 1.08, cy + r_in * 0.85),
                ]
                d.polygon(pts, outline=glyph_color, width=stroke)
            else:  # Square
                s = r_in * 0.90
                d.rectangle([cx - s, cy - s, cx + s, cy + s], outline=glyph_color, width=stroke)
        else:  # Xbox face labels mapped by physical position
            label = {"A": "B", "B": "A", "X": "Y", "Y": "X"}[role]
            font = _load_font(int(h * 0.60))
            _draw_centered_text(d, cx, cy, label, font, glyph_color)
    elif role in ("L", "R", "ZL", "ZR"):
        if style in ("ps5", "ps4"):
            label = {"L": "L1", "R": "R1", "ZL": "L2", "ZR": "R2"}[role]
        else:
            label = {"L": "LB", "R": "RB", "ZL": "LT", "ZR": "RT"}[role]
        font = _load_font(int(h * 0.44))
        _draw_centered_text(d, cx, cy, label, font, fg)
    elif role == "PLUS":
        if style in ("ps5", "xbox"):
            # 3 horizontal menu lines
            bar_w = w * 0.44
            bar_h = max(2, int(4.2 * ss))
            for dy in (-h * 0.14, 0, h * 0.14):
                d.rounded_rectangle(
                    [cx - bar_w / 2, cy + dy - bar_h / 2, cx + bar_w / 2, cy + dy + bar_h / 2],
                    radius=bar_h // 2, fill=fg,
                )
        else:
            font = _load_font(int(h * 0.30))
            _draw_centered_text(d, cx, cy, "OPT", font, fg)
    elif role == "MINUS":
        if style == "ps5":
            # 3 subtle angled create bars
            bar_h = h * 0.32
            bar_w = max(2, int(3.8 * ss))
            for dx in (-w * 0.14, 0, w * 0.14):
                d.rounded_rectangle(
                    [cx + dx - bar_w / 2, cy - bar_h / 2, cx + dx + bar_w / 2, cy + bar_h / 2],
                    radius=bar_w // 2, fill=fg,
                )
        elif style == "ps4":
            font = _load_font(int(h * 0.32))
            _draw_centered_text(d, cx, cy, "SH", font, fg)
        else:
            # Xbox View (two overlapping squares)
            s = r_in * 0.62
            sw = max(2, int(3.6 * ss))
            d.rectangle([cx - s * 1.1, cy - s * 1.1, cx + s * 0.35, cy + s * 0.35], outline=fg, width=sw)
            d.rectangle([cx - s * 0.35, cy - s * 0.35, cx + s * 1.1, cy + s * 1.1], fill=bg, outline=fg, width=sw)

    return im.resize(size, Image.Resampling.LANCZOS)


def build_button_atlas_uasset(raw_uasset: bytes, style: str) -> tuple[bytes, Image.Image]:
    """Return patched T_ui_Font_PictureIcon_D.uasset bytes (and decoded preview image)."""
    style = style.strip().lower()
    if style not in VALID_STYLES:
        raise ValueError(f"Estilo de botones no soportado: {style!r}")
    if len(raw_uasset) != DXT5_OFFSET + DXT5_BYTES + 24:
        raise ValueError("Tamaño inesperado de T_ui_Font_PictureIcon_D.uasset.")
    img = decode_dxt5(raw_uasset)
    if style == "nintendo":
        return raw_uasset, img

    dirty: list[tuple[int, int, int, int]] = []
    for role, variant, (x0, y0, x1, y1) in ICON_SLOTS:
        # Clear previous icon region cleanly before pasting replacement
        for y in range(y0, y1):
            for x in range(x0, x1):
                img.putpixel((x, y), (0, 0, 0, 0))
        icon = _render_icon(style, role, variant, (x1 - x0, y1 - y0))
        img.alpha_composite(icon, (x0, y0))
        dirty.append((x0, y0, x1, y1))

    patched = encode_dxt5_blocks(raw_uasset, img, dirty)
    return patched, img
