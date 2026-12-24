"""Extract a factual overworld treasure catalog from the pinned Dandori map data."""

import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DANDORI = ROOT / "external" / "DandoriDesktop"
MAPS = {"Area001": "Sun-Speckled Terrace", "Area002": "Blossoming Arcadia",
        "Area003": "Serene Shores", "Area010": "Hero's Hideaway",
        "Area004": "Giant's Hearth", "Area006": "Primordial Thicket"}
COMMIT = "69df427"


def main() -> None:
    revision = subprocess.check_output(["git", "-C", str(DANDORI), "rev-parse", "--short", "HEAD"], text=True).strip()
    if revision != COMMIT:
        raise SystemExit(f"Expected Dandori revision {COMMIT}, found {revision}")
    records = []
    for area_index, (map_id, area) in enumerate(MAPS.items()):
        path = DANDORI / "src" / "assets" / "mapData" / map_id / "day.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        treasures = data.get("treasure", [])
        if len(treasures) > 256:
            raise SystemExit(f"Too many markers in {map_id}")
        for index, marker in enumerate(treasures):
            if marker.get("infoType") != "treasure" or not marker.get("treasureId"):
                raise SystemExit(f"Unexpected marker in {map_id} at {index}")
            records.append({"id": 0x504B5000 + area_index * 256 + index, "area": area,
                            "map": map_id, "marker": index, "treasure_id": marker["treasureId"],
                            "name": marker["name"], "position": marker["transform"]["translation"]})
    output = ROOT / "worlds" / "pikmin4" / "treasures.json"
    output.write_text(json.dumps({"source_revision": revision, "treasures": records},
                                 ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(records)} treasure markers to {output}")
    selector = next((DANDORI / "src" / "components").rglob("MapSelect.jsx"), None)
    if selector is None:
        selector = next((DANDORI / "src").rglob("MapSelect.jsx"))
    names = {key: json.loads(value) for key, value in re.findall(
        r'"((?:Area|Cave)\d+)"\s*:\s*("(?:[^"\\]|\\.)*")', selector.read_text(encoding="utf-8"))}
    root = DANDORI / "src" / "assets" / "mapData"
    extra = []
    for path in sorted(root.rglob("*.json")):
        relative = path.relative_to(root)
        if len(relative.parts) != 2:
            continue
        group = relative.parts[0]
        if group in MAPS and path.name == "day.json":
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            continue
        for index, marker in enumerate(data.get("treasure", [])):
            if group.startswith("Cave"):
                kind = "cave"
            elif group in MAPS and path.name == "olimar.json":
                kind = "olimar"
            elif group == "Area500" and path.name == "day.json":
                kind = "command_post"
            else:
                raise SystemExit(f"Unclassified treasure source: {relative}")
            if marker.get("infoType") != "treasure" or not marker.get("treasureId"):
                raise SystemExit(f"Unexpected marker: {relative} #{index}")
            extra.append({"id": 0x504B7000 + len(extra), "kind": kind, "group": group,
                          "area": MAPS.get(group, names.get(group, group)), "map": relative.as_posix(),
                          "marker": index, "treasure_id": marker["treasureId"], "name": marker["name"],
                          "position": marker["transform"]["translation"]})
    out = output.with_name("treasure_candidates.json")
    out.write_text(json.dumps({"source_revision": revision, "treasures": extra},
                              ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(extra)} additional candidates to {out}")


if __name__ == "__main__":
    main()
