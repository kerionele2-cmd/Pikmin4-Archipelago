"""Experimental Archipelago client for a future Pluckomp file adapter."""

import asyncio
import logging
import os
from collections import Counter
from pathlib import Path

from CommonClient import CommonContext, ClientStatus, get_base_parser, server_loop
from worlds.pikmin4.data import (ITEM_IDS, LOCATION_IDS, LOCATION_CATEGORIES, WORLD_CHECKS_BY_ID,
                                 TREASURES, CANDIDATES, STORY_EXTRA, STORY_MARKERS, SST_STORY)

from bridge import (SCHEMA_VERSION, goal_reached, goal_message, read_checks, write_native_snapshot, write_native_catalog,
                    write_native_treasure_items, write_snapshot, write_text_atomic)

logger = logging.getLogger("Pikmin4Client")


class Pikmin4Context(CommonContext):
    game = "Pikmin 4"
    items_handling = 0b111

    def __init__(self, address: str | None, password: str | None, name: str | None, bridge_dir: Path):
        super().__init__(address, password)
        self.auth = name
        self.bridge_dir = bridge_dir
        self.items_synced = False
        self.catalog = None

    def on_package(self, cmd: str, args: dict) -> None:
        if cmd == "Connected":
            self.catalog = args.get("slot_data")
        # AP may omit ReceivedItems when the initial inventory is empty.
        if cmd == "Connected" or (cmd == "ReceivedItems" and args.get("index") == 0):
            self.items_synced = True

    async def server_auth(self, password_requested: bool = False) -> None:
        if password_requested and not self.password and os.environ.get("P4AP_HEADLESS_CLIENT"):
            raise RuntimeError("El servidor requiere contraseña. Introdúcela en el lanzador.")
        await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect()

    async def connection_closed(self) -> None:
        self.items_synced = False
        self.catalog = None
        try:
            write_snapshot(self.bridge_dir / "tracker-status.json", {"connected": False})
        except OSError:
            logger.exception("Could not update tracker status")
        await super().connection_closed()


async def watch_game(ctx: Pikmin4Context) -> None:
    last_snapshot = None
    last_checks = None
    last_tracker = None
    while not ctx.exit_event.is_set():
        if ctx.slot is None or ctx.team is None or not ctx.server_seed_name or not ctx.items_synced:
            last_snapshot = None
            last_checks = None
            last_tracker = None
            await asyncio.sleep(0.5)
            continue

        session = {"seed": ctx.server_seed_name, "team": ctx.team, "slot": ctx.slot}
        items = [
            {"index": index, "item": item.item, "location": item.location,
             "player": item.player, "flags": item.flags}
            for index, item in enumerate(ctx.items_received)
        ]
        snapshot = {"schema_version": SCHEMA_VERSION, "session": session, "items": items}
        if snapshot != last_snapshot:
            try:
                write_snapshot(ctx.bridge_dir / "items.json", snapshot)
                write_native_snapshot(ctx.bridge_dir / "items.native", snapshot)
                try:
                    notif_lines = ["P4NT1"]
                    for idx, it in enumerate(ctx.items_received):
                        try:
                            iname = ctx.item_names.lookup_in_slot(it.item, ctx.slot)
                        except Exception:
                            iname = f"Item {it.item}"
                        if it.player == ctx.slot:
                            sname = ""
                        else:
                            sname = ctx.player_names.get(it.player, f"P{it.player}")
                        iname = str(iname).replace("|", " ").replace("\n", " ").strip()[:48]
                        sname = str(sname).replace("|", " ").replace("\n", " ").strip()[:32]
                        notif_lines.append(f"{idx}|{int(it.flags)}|{iname}|{sname}")
                    write_text_atomic(ctx.bridge_dir / "notifications.native", "\n".join(notif_lines) + "\n")
                except Exception:
                    logger.debug("Could not write notifications.native", exc_info=True)
                if isinstance(ctx.catalog, dict) and ctx.catalog.get("schema_version") == SCHEMA_VERSION:
                    write_native_catalog(ctx.bridge_dir / "locations.native", session, ctx.catalog,
                                         TREASURES + CANDIDATES + STORY_EXTRA, STORY_MARKERS + SST_STORY,
                                         world_checks_by_id=WORLD_CHECKS_BY_ID)
                    write_native_treasure_items(ctx.bridge_dir / "treasure-items.native")
                    activity = ctx.catalog.get("creature_activity", 1)
                    if type(activity) is not int or activity not in (0, 1, 2):
                        logger.warning("Invalid creature activity %r; using normal", activity)
                        activity = 1
                    write_text_atomic(ctx.bridge_dir / "game-settings.native", f"P4GS1\n{activity}\n")
                    comps = ctx.catalog.get("story_components") or {}
                    rand_red = 1 if isinstance(comps, dict) and comps.get("randomize_red_onion") else 0
                    write_text_atomic(ctx.bridge_dir / "onion-mode.native", f"P4OM1\n{rand_red}\n")
                    oatchi_on = 1 if isinstance(comps, dict) and comps.get("oatchi_logic") else 0
                    write_text_atomic(ctx.bridge_dir / "oatchi-mode.native", f"P4OT1\n{oatchi_on}\n")
                    raw_order = ctx.catalog.get("area_order")
                    if (isinstance(raw_order, list) and len(raw_order) == 6
                            and all(type(x) is int for x in raw_order) and sorted(raw_order) == [0, 1, 2, 3, 4, 5]):
                        area_order = raw_order
                    else:
                        area_order = [0, 1, 2, 3, 4, 5]
                    write_text_atomic(ctx.bridge_dir / "area-order.native",
                                      "P4AO1\n" + " ".join(str(x) for x in area_order) + "\n")
                    spark_mode = ctx.catalog.get("area_sparklium_requirement", 0)
                    if type(spark_mode) is not int or spark_mode not in (0, 1):
                        spark_mode = 0
                    write_text_atomic(ctx.bridge_dir / "area-sparklium.native", f"P4AS1\n{spark_mode}\n")
                    cave_mode = ctx.catalog.get("cave_mode")
                    if type(cave_mode) is not int or cave_mode not in (0, 1, 2):
                        has_caves = any(t.get("kind") == "cave" for t in ctx.catalog.get("treasures", []))
                        cave_mode = 1 if has_caves else 0
                    dandori_cave_mode = ctx.catalog.get("dandori_cave_mode", 0)
                    if type(dandori_cave_mode) is not int or dandori_cave_mode not in (0, 1, 2):
                        dandori_cave_mode = 0
                    write_text_atomic(ctx.bridge_dir / "cave-mode.native",
                                      f"P4CV1\n{cave_mode}\n{dandori_cave_mode}\n")
                    catalog = {"session": session, **ctx.catalog}
                    write_text_atomic(ctx.bridge_dir / "mission-goal.native",
                                      goal_message(catalog.get("goal"), lang=os.environ.get("P4AP_LANG", "en")) + "\n")
                    gtype = catalog.get("goal", {}).get("type", "") if isinstance(catalog.get("goal"), dict) else ""
                    write_text_atomic(ctx.bridge_dir / "goal-type.native", f"{gtype}\n")
                    if "world_check_ids" in catalog:
                        catalog["world_checks"] = [WORLD_CHECKS_BY_ID[i] for i in catalog["world_check_ids"]
                                                   if i in WORLD_CHECKS_BY_ID]
                    write_snapshot(ctx.bridge_dir / "catalog.json", catalog)
                    preset = ctx.catalog.get("dandori_preset")
                    if isinstance(preset, dict):
                        write_snapshot(ctx.bridge_dir / "dandori-slot-preset.json", preset)
                    else:
                        (ctx.bridge_dir / "dandori-slot-preset.json").unlink(missing_ok=True)
                last_snapshot = snapshot
            except OSError:
                logger.exception("Could not write the game snapshot")

        valid_ids = set(LOCATION_IDS.values())
        native = read_checks(ctx.bridge_dir / "checks.json", session, valid_ids)
        manual = read_checks(ctx.bridge_dir / "manual-checks.json", session, valid_ids)
        result = None
        if native is not None or manual is not None:
            result = ((native[0] if native else set()) | (manual[0] if manual else set()),
                      bool(native and native[1]))
        if result is not None:
            checks, goal = result
            if checks != last_checks:
                ctx.locations_checked.update(checks)
                await ctx.send_msgs([{"cmd": "LocationChecks", "locations": sorted(checks)}])
                last_checks = checks.copy()
        goal_config = ctx.catalog.get("goal") if isinstance(ctx.catalog, dict) else None
        if isinstance(goal_config, dict) and goal_config.get("type") in ("rescue_olimar", "olimar_shipwreck", "defeat_louie"):
            reached = bool(result is not None and result[1])
        else:
            reached = goal_reached(goal_config, ctx.items_received) if isinstance(goal_config, dict) else (
                result is not None and result[1])
        if reached and not ctx.finished_game:
            await ctx.send_msgs([{"cmd": "StatusUpdate", "status": ClientStatus.CLIENT_GOAL}])
            ctx.finished_game = True
        location_names = {value: name for name, value in LOCATION_IDS.items()}
        item_names = {value: name for name, value in ITEM_IDS.items()}
        inventory = Counter(item.item for item in ctx.items_received)
        tracker = {
            "connected": True, "session": session, "slot_name": ctx.auth,
            "locations": [{"id": loc, "name": location_names.get(loc, str(loc)),
                           "category": LOCATION_CATEGORIES.get(loc, "General"),
                           "checked": loc in ctx.checked_locations}
                          for loc in sorted(ctx.server_locations)],
            "inventory": [{"id": item_id, "name": item_names.get(item_id, str(item_id)), "count": count}
                          for item_id, count in sorted(inventory.items())],
            "goal": goal_config, "goal_reached": bool(reached),
            "areas": ctx.catalog.get("areas", []) if isinstance(ctx.catalog, dict) else [],
            "dandori_preset": ctx.catalog.get("dandori_preset") if isinstance(ctx.catalog, dict) else None,
            "story_components": ctx.catalog.get("story_components", {}) if isinstance(ctx.catalog, dict) else {},
        }
        if tracker != last_tracker:
            try:
                write_snapshot(ctx.bridge_dir / "tracker.json", tracker)
                write_snapshot(ctx.bridge_dir / "tracker-status.json", {"connected": True})
                last_tracker = tracker
            except OSError:
                logger.exception("Could not update tracker")
        await asyncio.sleep(0.5)


async def main(args) -> None:
    ctx = Pikmin4Context(args.connect, args.password or os.environ.get("P4AP_SERVER_PASSWORD"), args.name, args.bridge_dir)
    ctx.server_task = asyncio.create_task(server_loop(ctx), name="server loop")
    watcher = asyncio.create_task(watch_game(ctx), name="game watcher")
    if not os.environ.get("P4AP_HEADLESS_CLIENT"):
        ctx.run_cli()
    try:
        await ctx.exit_event.wait()
    finally:
        await watcher
        await ctx.shutdown()


if __name__ == "__main__":
    logging.getLogger().setLevel(logging.INFO)
    parser = get_base_parser("Experimental Pikmin 4 Archipelago client")
    parser.add_argument("--name", required=True, help="Archipelago slot name")
    parser.add_argument("--bridge-dir", type=Path, required=True, help="Directory shared with the game adapter")
    asyncio.run(main(parser.parse_args()))
