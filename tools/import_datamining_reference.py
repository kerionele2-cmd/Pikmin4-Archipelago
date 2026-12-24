"""Index the pinned Pikmin 4 datamining checkout and cross-reference AP markers.

The output records source locations and evidence. Spatial matches alone do not
establish that a runtime actor or save flag is the same as an AP location.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
from pathlib import Path
import re
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REVISION = "c1bd71243477ddfe4754f2b30fac2ee16eebbe5e"
DEFAULT_SOURCE = ROOT / "build/references/Pikmin-4-Datamining"
OUTPUT = ROOT / "references/datamining"
PLACEMENT = re.compile(r"^AP_(Area\d+|Cave\d+_F\d+)_P_(.+)$")
TOLERANCE = 0.2


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def position(value):
    if isinstance(value, dict) and all(isinstance(value.get(k), (int, float)) for k in "XYZ"):
        return [value[k] for k in "XYZ"]
    return None


def plain_name(value):
    return " ".join(re.sub(r"\[[^\]]*\]", "", value).split()) if isinstance(value, str) else None


def actor_mode(kind):
    if "Night" in kind:
        return "night"
    if "Hero_" in kind:
        return "olimar"
    if "Day" in kind:
        return "day"
    return "shared"


def read_placements(source):
    records = []
    by_map = collections.defaultdict(list)
    for path in sorted((source / "Maps").rglob("AP_*.json")):
        match = PLACEMENT.match(path.stem)
        if not match or "ActorPlacementInfo" not in path.parts:
            continue
        group, kind = match.groups()
        data = read_json(path)
        for index, entry in enumerate(data[0].get("Properties", {}).get("ActorGeneratorList", [])):
            transform = entry.get("InitTransform", {})
            xyz = position(transform.get("Translation"))
            actor = entry.get("SoftRefActorClass", {}).get("AssetPathName")
            if not xyz or not actor:
                continue
            gen = entry.get("GenerateInfo", {})
            rebirth = entry.get("RebirthInfo", {})
            record = {"source": path.relative_to(source).as_posix(), "index": index,
                      "map": group, "kind": kind, "mode": actor_mode(kind), "actor": actor,
                      "position": xyz, "rotation": transform.get("Rotation"),
                      "scale": transform.get("Scale3D"), "spawn_count": gen.get("GenerateNum"),
                      "debug_unique_id": str(gen["DebugUniqueId"]) if "DebugUniqueId" in gen else None,
                      "activity": rebirth.get("ActivityTime"), "rebirth": rebirth.get("RebirthType")}
            for key, value in (("wake_conditions", gen.get("WakeCond")),
                               ("birth_conditions", rebirth.get("BirthCond")),
                               ("erase_conditions", rebirth.get("EraseCond"))):
                if value:
                    record[key] = value
            by_map[group].append(record)
            records.append(record)
    return records, by_map


def read_parameters(source):
    result = []
    for category, filename, loc in (("enemy", "Enemy Data/BaseData.json", "GenseiName"),
                                    ("treasure", "Treasure Data/BaseData.json", "OtakaraName_Result")):
        names = {}
        for language in ("en-US", "es"):
            path = source / "Localization" / loc / language / f"{loc}.json"
            names[language] = read_json(path).get(loc, {}) if path.exists() else {}
        for internal, values in read_json(source / filename)[0]["Rows"].items():
            result.append({"category": category, "internal_id": internal,
                           "names": {lang: plain_name(table.get(internal)) for lang, table in names.items()},
                           "parameters": values, "source": filename})
    return result


def write_inventory(source):
    """Index tracked paths and PNG dimensions without copying game artwork."""
    tree = subprocess.check_output(["git", "-C", str(source), "ls-tree", "-r", "-l", "-z", "HEAD"])
    count = 0
    with (OUTPUT / "files.jsonl").open("w", encoding="utf-8", newline="\n") as stream:
        for entry in tree.split(b"\0"):
            if not entry:
                continue
            metadata, raw_path = entry.split(b"\t", 1)
            _, kind, blob, size = metadata.decode().split()
            if kind != "blob":
                continue
            path = raw_path.decode("utf-8")
            item = {"path": path, "bytes": int(size), "git_blob": blob}
            if path.lower().endswith(".png"):
                with (source / path).open("rb") as image:
                    header = image.read(24)
                if header[:8] == b"\x89PNG\r\n\x1a\n" and len(header) == 24:
                    item["width"], item["height"] = struct.unpack(">II", header[16:24])
            stream.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")
            count += 1
    return count


def write_localization_index(source):
    tables = []
    for folder in sorted((source / "Localization").iterdir()):
        if not folder.is_dir():
            continue
        languages = sorted(p.name for p in folder.iterdir() if p.is_dir())
        path = folder / "en-US" / f"{folder.name}.json"
        if not path.exists():
            path = folder / f"{folder.name}.json"
        if not path.exists():
            continue
        data = read_json(path)
        table = data.get(folder.name, {}) if isinstance(data, dict) else {}
        if isinstance(table, dict):
            tables.append({"table": folder.name, "languages": languages, "keys": sorted(table)})
    with (OUTPUT / "localization-keys.jsonl").open("w", encoding="utf-8", newline="\n") as stream:
        for table in tables:
            stream.write(json.dumps(table, ensure_ascii=False, separators=(",", ":")) + "\n")
    return len(tables)


def condition_index(placements):
    """Keep condition names and source references without assuming their semantics."""
    result = {}
    for placement in placements:
        for phase in ("wake_conditions", "birth_conditions", "erase_conditions"):
            for condition in placement.get(phase, []):
                name = condition.get("Condition")
                if not name:
                    continue
                key = f"{phase}/{name}"
                entry = result.setdefault(key, {"count": 0, "examples": []})
                entry["count"] += 1
                if len(entry["examples"]) < 3:
                    entry["examples"].append({"source": placement["source"], "index": placement["index"],
                                              "condition": condition})
    return result


def map_group(marker):
    path = marker.get("map", "")
    stem = Path(path).stem
    return stem if re.fullmatch(r"Cave\d+_F\d+", stem) else path.split("/")[0].removesuffix(".json")


def wanted_mode(marker):
    mode = marker.get("mode", marker.get("kind", "day"))
    return mode if mode in ("day", "night", "olimar") else "shared" if mode == "command_post" else None


def crosswalk(by_map, parameters):
    actor_ids = collections.defaultdict(set)
    for row in parameters:
        actor = row["parameters"].get("ActorName")
        if actor:
            actor_ids[actor.casefold()].add((row["category"], row["internal_id"]))
    output = []
    for filename, field in (("treasures.json", "treasures"), ("treasure_candidates.json", "treasures"),
                            ("world_checks.json", "markers"), ("story_catalog.json", "markers"),
                            ("exploration_catalog.json", "markers")):
        for marker in read_json(ROOT / "worlds/pikmin4" / filename)[field]:
            pos = marker.get("position", {})
            xyz = [pos.get(k) for k in "xyz"]
            mode = wanted_mode(marker)
            matches = []
            if all(isinstance(v, (int, float)) for v in xyz):
                for placement in by_map.get(map_group(marker), []):
                    if mode is not None and placement["mode"] not in (mode, "shared"):
                        continue
                    distance = math.dist(xyz, placement["position"])
                    if distance > TOLERANCE:
                        continue
                    kind = placement["kind"]
                    if marker.get("category") == "encounters" and "Teki" not in kind:
                        continue
                    actor_name = placement["actor"].rsplit("/", 1)[-1].split(".")[0]
                    if "treasure_id" in marker and ("treasure", marker["treasure_id"]) not in actor_ids[actor_name.casefold()]:
                        continue
                    matches.append({"source": placement["source"], "index": placement["index"],
                                    "actor": placement["actor"], "distance": round(distance, 6)})
            status = ("unmatched" if not matches else "ambiguous" if len(matches) > 1 else
                      "identity_and_position" if "treasure_id" in marker else "spatial_unique")
            output.append({"ap_id": marker["id"], "catalog": filename, "status": status, "matches": matches})
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    args = parser.parse_args()
    source = args.source.resolve()
    revision = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    if revision != REVISION:
        raise SystemExit(f"Expected {REVISION}, found {revision}. Review the source before updating the pin.")
    records, by_map = read_placements(source)
    parameters = read_parameters(source)
    matches = crosswalk(by_map, parameters)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    file_count = write_inventory(source)
    table_count = write_localization_index(source)
    with (OUTPUT / "placements.jsonl").open("w", encoding="utf-8", newline="\n") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
    write_json(OUTPUT / "parameters.json", parameters)
    write_json(OUTPUT / "ap-crosswalk.json", matches)
    write_json(OUTPUT / "conditions.json", condition_index(records))
    summary = {"source": "https://github.com/Echocolat/Pikmin-4-Datamining", "revision": revision,
               "file_count": file_count, "localization_tables": table_count,
               "placement_count": len(records), "parameter_count": len(parameters),
               "crosswalk": dict(collections.Counter(v["status"] for v in matches)),
               "catalogs": {name: dict(collections.Counter(v["status"] for v in matches if v["catalog"] == name))
                            for name in sorted({v["catalog"] for v in matches})},
               "position_tolerance": TOLERANCE}
    write_json(OUTPUT / "summary.json", summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
