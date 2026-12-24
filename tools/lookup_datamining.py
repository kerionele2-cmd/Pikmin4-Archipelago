"""Look up indexed Pikmin 4 data by AP ID, actor, asset path, or text key."""
import argparse
import json
from pathlib import Path
import re

from import_datamining_reference import DEFAULT_SOURCE, OUTPUT, read_json


def lines(path):
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=20)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("ap").add_argument("id", type=lambda s: int(s, 0))
    sub.add_parser("actor").add_argument("query")
    sub.add_parser("asset").add_argument("query")
    sub.add_parser("image").add_argument("query")
    text = sub.add_parser("text")
    text.add_argument("table")
    text.add_argument("key")
    text.add_argument("--language", default="es-419")
    text.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")

    if args.command == "ap":
        match = next((v for v in read_json(OUTPUT / "ap-crosswalk.json") if v["ap_id"] == args.id), None)
        refs = {(m["source"], m["index"]) for m in match["matches"]} if match else set()
        result = {"crosswalk": match, "placements": [p for p in lines(OUTPUT / "placements.jsonl")
                  if (p["source"], p["index"]) in refs]}
    elif args.command == "actor":
        query = args.query.casefold()
        parameters = [p for p in read_json(OUTPUT / "parameters.json")
                      if query in json.dumps(p, ensure_ascii=False).casefold()]
        placements = [p for p in lines(OUTPUT / "placements.jsonl") if query in p["actor"].casefold()]
        result = {"parameter_matches": len(parameters), "parameters": parameters[:args.limit],
                  "placement_matches": len(placements), "placements": placements[:args.limit]}
    elif args.command == "asset":
        matches = [p for p in lines(OUTPUT / "files.jsonl") if args.query.casefold() in p["path"].casefold()]
        result = {"count": len(matches), "files": matches[:args.limit]}
    elif args.command == "image":
        matches = [p for p in lines(OUTPUT / "ui-images.jsonl") if args.query.casefold() in p["path"].casefold()]
        result = {"count": len(matches), "images": matches[:args.limit]}
    else:
        if not all(re.fullmatch(r"[A-Za-z0-9_-]+", v) for v in (args.table, args.language)):
            parser.error("Invalid table or language")
        path = args.source / "Localization" / args.table / args.language / f"{args.table}.json"
        result = {"source": str(path), "value": read_json(path).get(args.table, {}).get(args.key)}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
