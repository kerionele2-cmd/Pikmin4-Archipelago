"""Import optional discovery checks from the pinned Dandori daytime maps."""
import json
import subprocess

from import_dandori_catalog import ROOT, DANDORI, MAPS, COMMIT

GROUPS = ("entrances", "wild", "routes", "materials")


def category(key, marker):
    if key in ("cave-entrance", "cave-challenge", "cave-battle"):
        return "entrances"
    if key in ("structure-bridge", "ridable-geyser"):
        return "routes"
    if key == "pile-materials":
        return "materials"
    return None


def main():
    revision = subprocess.check_output(["git", "-C", str(DANDORI), "rev-parse", "--short", "HEAD"],
                                       text=True).strip()
    if revision != COMMIT:
        raise SystemExit(f"Expected {COMMIT}, found {revision}")
    records = []
    for area_index, (group, area) in enumerate(MAPS.items()):
        path = DANDORI / "src/assets/mapData" / group / "day.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        counts = dict.fromkeys(GROUPS, 0)
        for key in sorted(data):
            for marker in data[key]:
                kind = category(key, marker)
                if not kind:
                    continue
                index = counts[kind]
                if index >= 256:
                    raise SystemExit(f"Too many {kind} markers in {group}")
                counts[kind] += 1
                records.append({"id": 0x504BC000 + area_index * 0x1000 + GROUPS.index(kind) * 0x100 + index,
                                "area": area, "group": group, "map": group + "/day.json",
                                "kind": kind, "type": key,
                                "index": index, "position": marker["transform"]["translation"],
                                **({"destination": marker["toMapId"]} if marker.get("toMapId") else {})})
    root = DANDORI / "src/assets/mapData"
    paths = sorted(list(root.glob("Cave*/Cave*_F*.json")) + list(root.glob("Area*/olimar.json")))
    wild_count = 0
    for path in paths:
        group = path.parent.name
        data = json.loads(path.read_text(encoding="utf-8"))
        for key in sorted(data):
            if not key.startswith("pikmin-"):
                continue
            for marker in data[key]:
                if marker.get("infoType") != "pikmin":
                    continue
                records.append({"id": 0x504C4000 + wild_count, "area": MAPS.get(group),
                                "group": group, "map": path.relative_to(root).as_posix(),
                                "kind": "wild", "type": key, "index": wild_count,
                                "position": marker["transform"]["translation"]})
                wild_count += 1
    output = ROOT / "worlds/pikmin4/exploration_catalog.json"
    output.write_text(json.dumps({"source_revision": revision, "markers": records},
                                 ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(records)} discovery markers to {output}")


if __name__ == "__main__":
    main()
