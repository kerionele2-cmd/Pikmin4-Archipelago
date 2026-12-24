"""Generate the launcher's original botanical icon. Requires Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]


def curve(points, steps=32):
    p0, p1, p2, p3 = points
    return [tuple((1-t)**3*p0[i] + 3*(1-t)**2*t*p1[i] + 3*(1-t)*t*t*p2[i] + t**3*p3[i]
                  for i in range(2)) for t in (n/steps for n in range(steps+1))]


def main():
    size = 512
    art = Image.new("RGBA", (size, size))
    draw = ImageDraw.Draw(art)
    for y in range(size):
        t = y / size
        draw.line((0, y, size, y), fill=(int(22+8*t), int(65-25*t), int(65-18*t), 255))
    mask = Image.new("L", (size, size))
    ImageDraw.Draw(mask).rounded_rectangle((12, 12, 500, 500), radius=112, fill=255)
    art.putalpha(mask)
    draw = ImageDraw.Draw(art)
    draw.rounded_rectangle((15, 15, 497, 497), radius=109, outline="#447b6d", width=5)
    draw.ellipse((91, 344, 421, 427), outline="#438477", width=4)
    draw.ellipse((129, 356, 383, 413), outline="#38695d", width=3)
    stem = curve(((248, 379), (226, 299), (276, 239), (269, 161)))
    draw.line(stem, fill="#c5ef79", width=13, joint="curve")
    left = curve(((252, 272), (178, 282), (108, 222), (97, 151)))
    left += curve(((97, 151), (181, 151), (245, 185), (252, 272)))
    draw.polygon(left, fill="#79c679")
    right = curve(((269, 225), (260, 143), (327, 91), (410, 85)))
    right += curve(((410, 85), (397, 171), (341, 225), (269, 225)))
    draw.polygon(right, fill="#b8e76b")
    draw.line(curve(((251, 266), (208, 224), (167, 192), (115, 162))),
              fill="#3e8058", width=5)
    draw.line(curve(((270, 218), (301, 166), (350, 125), (391, 100))),
              fill="#6aab53", width=5)
    for x, y, r in ((91, 101, 6), (432, 258, 5), (394, 307, 4)):
        draw.ellipse((x-r, y-r, x+r, y+r), fill="#a6db72")
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    art.resize((80, 80), Image.Resampling.LANCZOS).save(out / "launcher-mark.png")
    art.save(out / "launcher.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
                                         (128, 128), (256, 256)])


if __name__ == "__main__":
    main()
