"""Measure exported UI PNGs for layout and artwork research. Requires Pillow."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

from PIL import Image

from import_datamining_reference import DEFAULT_SOURCE, OUTPUT, REVISION


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    args = parser.parse_args()
    source = args.source.resolve()
    revision = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    if revision != REVISION:
        raise SystemExit(f"Expected {REVISION}, found {revision}")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    count = 0
    with (OUTPUT / "ui-images.jsonl").open("w", encoding="utf-8", newline="\n") as output:
        for path in sorted((source / "UI").rglob("*.png")):
            with Image.open(path) as image:
                rgba = image.convert("RGBA")
                alpha = rgba.getchannel("A")
                histogram = alpha.histogram()
                sample = rgba.copy()
                sample.thumbnail((48, 48), Image.Resampling.NEAREST)
                pixels = getattr(sample, "get_flattened_data", sample.getdata)()
                colors = Counter((r >> 3, g >> 3, b >> 3) for r, g, b, a in pixels if a)
                record = {"path": path.relative_to(source).as_posix(), "size": list(rgba.size),
                          "alpha_bounds": alpha.getbbox(), "transparent_pixels": histogram[0],
                          "opaque_pixels": histogram[255],
                          "partial_pixels": sum(histogram[1:255]),
                          "sample_palette_5bit": [list(rgb) for rgb, _ in colors.most_common(5)]}
            output.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
            count += 1
    print(f"Indexed {count} UI images")


if __name__ == "__main__":
    main()
