"""Build optional AP check slots from the pinned map markers."""
import json
import subprocess
from pathlib import Path

from import_dandori_catalog import ROOT, DANDORI, MAPS, COMMIT

BASE = 0x50500000
GROUPS = ("encounters", "breakables", "mechanisms", "discoveries")


def category(key, marker, mode):
    kind = marker.get("infoType")
    if kind == "creature":
        return "encounters"
    if kind == "breakable" or (kind == "pile" and key == "pile-glowpellets"):
        return "breakables"
    if kind in ("gate", "switchable", "shortcut", "structure", "tunnel", "ridable", "candypop", "firepit"):
        if mode == "day" and key in ("structure-bridge", "ridable-geyser"):
            return None
        return "mechanisms"
    if kind in ("hazard", "water", "base", "platform"):
        return "discoveries"
    if kind == "misc" and key in ("misc-icicle", "misc-pullrope", "misc-spiderwort", "misc-stick"):
        return "discoveries"
    if kind == "pile" and key == "pile-materials" and mode != "day":
        return "breakables"
    if kind == "cave" and mode in ("night", "olimar") and key in ("cave-entrance", "cave-challenge", "cave-battle"):
        return "discoveries"
    return None


def main():
    revision = subprocess.check_output(["git", "-C", str(DANDORI), "rev-parse", "--short", "HEAD"], text=True).strip()
    if revision != COMMIT:
        raise SystemExit(f"Expected {COMMIT}, found {revision}")
    candidates = json.loads((ROOT / "worlds/pikmin4/treasure_candidates.json").read_text(encoding="utf-8"))
    caves = {t["group"] for t in candidates["treasures"] if t["kind"] == "cave"}
    root = DANDORI / "src/assets/mapData"
    paths = [p for p in root.rglob("*.json") if len(p.relative_to(root).parts) == 2
             and (p.parent.name in MAPS or p.parent.name in caves or p.parent.name == "Area500")]
    records = []
    for path in sorted(paths, key=lambda p: p.relative_to(root).as_posix()):
        group = path.parent.name
        mode = "cave" if group in caves else path.stem
        if mode not in ("day", "night", "olimar", "cave") or (group == "Area500" and mode != "day"):
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for key in sorted(data):
            if not isinstance(data[key], list):
                continue
            for index, marker in enumerate(data[key]):
                if not isinstance(marker, dict) or "translation" not in marker.get("transform", {}):
                    continue
                kind = category(key, marker, mode)
                if kind is None:
                    continue
                records.append({"id": BASE + len(records), "category": kind, "group": group,
                                "area": MAPS.get(group), "mode": "command_post" if group == "Area500" else mode,
                                "map": path.relative_to(root).as_posix(), "type": key, "index": index,
                                "position": marker["transform"]["translation"]})
    out = ROOT / "worlds/pikmin4/world_checks.json"
    out.write_text(json.dumps({"source_revision": revision, "markers": records}, ensure_ascii=False,
                              separators=(",", ":")) + "\n", encoding="utf-8")
    from collections import Counter
    print(f"Wrote {len(records)} markers", dict(Counter(r["category"] for r in records)))


if __name__ == "__main__":
    main()
