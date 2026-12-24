"""Build the floral title sprite. Requires Pillow and resvg-py.

The flower motif references assets/title/archipelago-header.svg.
The lettering and surrounding botanical illustration are drawn for this project.
"""
from io import BytesIO
from pathlib import Path
import math
import re
import zlib

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
import resvg_py

ROOT = Path(__file__).resolve().parents[1]
W, H, SS = 900, 190, 2
SIZE = W * SS, H * SS


def svg_image(source, width, height):
    data = resvg_py.svg_to_bytes(svg_string=source, width=width, height=height)
    return Image.open(BytesIO(data)).convert("RGBA")


def gradient(stops):
    image = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(image)
    for y in range(SIZE[1]):
        t = y / (SIZE[1] - 1)
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if a <= t <= b:
                f = (t - a) / (b - a)
                color = tuple(round(x + (z - x) * f) for x, z in zip(ca, cb))
                draw.line((0, y, SIZE[0], y), fill=(*color, 255))
                break
    return image


def masked(color, mask):
    layer = color.copy()
    layer.putalpha(mask)
    return layer


def shifted(mask, x, y):
    out = Image.new("L", SIZE)
    out.paste(mask, (x, y))
    return out


def botanical_art():
    leaves = []
    def leaf(x, y, angle, scale):
        leaves.append(f'<g transform="translate({x} {y}) rotate({angle}) scale({scale})">'
                      '<path d="M0 0 C12 -29 39 -34 62 -27 C49 -3 24 10 0 0Z" '
                      'fill="url(#leaf)" stroke="#28662a" stroke-width="2.5"/>'
                      '<path d="M3 0 Q28 -15 54 -24 M23 -10 l-3 -9 M35 -16 l3 8" '
                      'fill="none" stroke="#c1e963" stroke-width="1.5" stroke-linecap="round" opacity=".85"/></g>')
    for args in [(107, 128, -35, 1.05), (98, 133, 163, .95), (86, 121, -103, 1.05),
                 (125, 128, 15, .72), (813, 132, -20, .85), (823, 133, 30, .75),
                 (826, 121, -67, .8), (765, 143, 155, .65)]:
        leaf(*args)
    def flower(x, y, r, phase):
        petals = []
        for i in range(5):
            angle = phase + i * 72
            petals.append(f'<g transform="translate({x} {y}) rotate({angle}) scale({r / 30})">'
                          '<path d="M0 1 C-17 -10 -18 -29 -5 -34 C10 -41 19 -22 9 -10 '
                          'C6 -5 3 -1 0 1Z" fill="url(#petal)" stroke="#8d9f46" stroke-width="1.6"/>'
                          '<path d="M-3 -7 Q-8 -19 -5 -28" fill="none" stroke="#fffce1" '
                          'stroke-width="2.4" stroke-linecap="round" opacity=".85"/></g>')
        return (''.join(petals) + f'<circle cx="{x}" cy="{y}" r="{r * .35}" '
                'fill="url(#pollen)" stroke="#a56d18" stroke-width="1.4"/>')
    flowers = flower(95, 88, 44, 5) + flower(829, 94, 22, 14)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
      <defs>
       <linearGradient id="leaf" x2=".8" y2="1"><stop stop-color="#d6fa65"/><stop offset=".48" stop-color="#72bd28"/><stop offset="1" stop-color="#257535"/></linearGradient>
       <radialGradient id="petal" cx=".38" cy=".25" r=".85"><stop stop-color="#fffef2"/><stop offset=".65" stop-color="#fff3b6"/><stop offset="1" stop-color="#e9bd55"/></radialGradient>
       <radialGradient id="pollen" cx=".32" cy=".25"><stop stop-color="#fff49a"/><stop offset=".5" stop-color="#ffd63d"/><stop offset="1" stop-color="#e69219"/></radialGradient>
      </defs>{''.join(leaves)}{flowers}</svg>'''


def main():
    # The official mark's flower is reimagined in the botanical illustration.
    # Rounded, heavy capitals echo the game's lettering.
    font = ImageFont.truetype(r"C:\Windows\Fonts\ariblk.ttf", 220 * SS)
    letters = Image.new("L", (2200 * SS, 300 * SS))
    ImageDraw.Draw(letters).text((0, 0), "ARCHIPELAGO", font=font, fill=255)
    letters = letters.crop(letters.getbbox())
    letters = letters.resize((int(660 * SS), int(98 * SS)), Image.Resampling.LANCZOS)
    mask = Image.new("L", SIZE)
    mask.paste(letters, (154 * SS, 39 * SS))
    # Round the corners very slightly, keeping the distinctive letter shapes.
    mask = mask.filter(ImageFilter.GaussianBlur(3 * SS)).point(lambda x: max(0, min(255, (x - 90) * 3)))
    outer = mask.filter(ImageFilter.MaxFilter(9))
    shadow = shifted(outer, 0, 7 * SS).filter(ImageFilter.GaussianBlur(2 * SS))
    art = masked(Image.new("RGBA", SIZE, (22, 54, 20, 255)), shadow)
    art = Image.alpha_composite(art, masked(Image.new("RGBA", SIZE, (40, 91, 26, 255)), shifted(outer, 0, 3 * SS)))
    art = Image.alpha_composite(art, masked(Image.new("RGBA", SIZE, (226, 248, 139, 255)), outer))
    fill = gradient([(0, (202, 249, 77)), (.24, (127, 218, 35)), (.51, (70, 175, 27)),
                     (.8, (42, 139, 29)), (1, (31, 103, 28))])
    art = Image.alpha_composite(art, masked(fill, mask))
    bevel = ImageChops.subtract(mask, shifted(mask, 0, 3 * SS))
    art = Image.alpha_composite(art, masked(Image.new("RGBA", SIZE, (236, 255, 157, 255)), bevel.point(lambda v: v * 3 // 4)))
    flowers = svg_image(botanical_art(), *SIZE)
    art = Image.alpha_composite(art, flowers).resize((W, H), Image.Resampling.LANCZOS)
    art.save(ROOT / "assets/title/archipelago-floral-preview.png")
    # The host panel renderer expects premultiplied RGBA.
    r, g, b, a = art.split()
    premultiplied = Image.merge("RGBA", (ImageChops.multiply(r, a), ImageChops.multiply(g, a),
                                        ImageChops.multiply(b, a), a)).tobytes()
    packed = zlib.compress(premultiplied, 9)
    lines = [", ".join(f"0x{v:02x}" for v in packed[i:i + 20]) for i in range(0, len(packed), 20)]
    header = ("/* Generated by tools/make_title_art.py. */\n#pragma once\n"
              f"#define P4AP_SPRITE_W {W}\n#define P4AP_SPRITE_H {H}\n"
              "static const unsigned char p4ap_sprite_z[] = {\n" + ",\n".join(lines) + "\n};\n")
    (ROOT / "native/p4ap_title_sprite.h").write_text(header, encoding="ascii")
    print(f"Created {W}x{H} sprite, {len(packed)} compressed bytes")


if __name__ == "__main__":
    main()
