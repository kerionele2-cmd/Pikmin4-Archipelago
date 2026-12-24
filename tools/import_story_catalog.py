"""Extract story collectible markers from the pinned Dandori map data."""
import json
from pathlib import Path
from import_dandori_catalog import ROOT, DANDORI, MAPS, COMMIT
import subprocess


def main():
    revision = subprocess.check_output(["git", "-C", str(DANDORI), "rev-parse", "--short", "HEAD"], text=True).strip()
    if revision != COMMIT:
        raise SystemExit(f"Expected {COMMIT}, got {revision}")
    root = DANDORI / "src/assets/mapData"
    paths = sorted([root / group / "day.json" for group in MAPS]
                   + list(root.glob("Cave*/Cave*_F*.json")))
    records = []
    for path in paths:
        group = path.parent.name
        data = json.loads(path.read_text(encoding="utf-8"))
        for key in sorted(data):
            if not isinstance(data[key], list):
                continue
            for index, marker in enumerate(data[key]):
                if not isinstance(marker, dict) or marker.get("infoType") not in ("onion", "castaway"):
                    continue
                kind = marker.get("color") if marker["infoType"] == "onion" else (
                    "leafling" if marker.get("isLeafling") else "castaway")
                records.append({"id": 0x504B9000 + len(records), "group": group,
                                "area": MAPS.get(group), "map": path.relative_to(root).as_posix(),
                                "kind": kind, "index": index,
                                "position": marker["transform"]["translation"]})
    output = ROOT / "worlds/pikmin4/story_catalog.json"
    output.write_text(json.dumps({"source_revision": revision, "markers": records},
                                 ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(records)} story markers")


if __name__ == "__main__":
    main()
