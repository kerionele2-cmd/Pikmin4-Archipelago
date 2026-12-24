"""Manually simulate check reports after the client writes items.json."""

import argparse
import json
from pathlib import Path

from bridge import SCHEMA_VERSION, write_snapshot


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bridge-dir", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("show")
    check = commands.add_parser("check")
    check.add_argument("location_id", type=lambda value: int(value, 0))
    commands.add_parser("goal")
    args = parser.parse_args()

    snapshot = json.loads((args.bridge_dir / "items.json").read_text(encoding="utf-8"))
    if snapshot.get("schema_version") != SCHEMA_VERSION:
        parser.error("Unsupported bridge schema")
    if args.command == "show":
        print(json.dumps(snapshot, indent=2, ensure_ascii=False))
        return

    path = args.bridge_dir / "checks.json"
    state = {"schema_version": SCHEMA_VERSION, "session": snapshot["session"],
             "checked_locations": [], "goal": False}
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))
        if existing.get("session") != state["session"] or existing.get("schema_version") != SCHEMA_VERSION:
            parser.error("checks.json belongs to another session. Use a separate bridge directory.")
        state = existing
    if args.command == "check":
        state["checked_locations"] = sorted(set(state["checked_locations"]) | {args.location_id})
    else:
        state["goal"] = True
    write_snapshot(path, state)


if __name__ == "__main__":
    main()
