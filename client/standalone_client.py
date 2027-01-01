"""Standalone Archipelago WebSocket client for Pikmin 4 (no AP source install required)."""

from __future__ import annotations

import asyncio
from collections import Counter
import importlib.util
import json
import logging
import os
from pathlib import Path
import ssl
import sys
from typing import Any
from urllib.parse import urlparse
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
RESOURCES = Path(getattr(sys, "_MEIPASS", ROOT))
if str(ROOT / "client") not in sys.path:
    sys.path.insert(0, str(ROOT / "client"))

from bridge import (  # noqa: E402
    EVENT_GOALS,
    SCHEMA_VERSION,
    goal_message,
    goal_reached,
    read_checks,
    write_native_catalog,
    write_native_snapshot,
    write_native_treasure_items,
    write_snapshot,
    write_text_atomic,
)


def _load_pikmin4_data():
    """Load worlds/pikmin4/data.py without importing worlds/pikmin4/__init__.py (zero AP dependency)."""
    world_dir = next((p for p in (ROOT / "worlds/pikmin4", RESOURCES / "worlds/pikmin4") if (p / "data.py").is_file()), None)
    if world_dir is None:
        raise FileNotFoundError("Could not find worlds/pikmin4/data.py")
    import pkgutil
    import types
    pkg_name = "_p4ap_standalone_data"
    pkg = types.ModuleType(pkg_name)
    pkg.__path__ = [str(world_dir)]
    sys.modules[pkg_name] = pkg
    spec = importlib.util.spec_from_file_location(f"{pkg_name}.data", world_dir / "data.py")
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = pkg_name
    orig_get_data = pkgutil.get_data

    def _local_get_data(package: str, resource: str):
        if package == pkg_name:
            return (world_dir / resource).read_bytes()
        return orig_get_data(package, resource)

    pkgutil.get_data = _local_get_data
    try:
        spec.loader.exec_module(mod)
    finally:
        pkgutil.get_data = orig_get_data
    return mod


_DATA = _load_pikmin4_data()
CANDIDATES = _DATA.CANDIDATES
ITEM_IDS = _DATA.ITEM_IDS
LOCATION_CATEGORIES = _DATA.LOCATION_CATEGORIES
LOCATION_IDS = _DATA.LOCATION_IDS
SST_STORY = _DATA.SST_STORY
STORY_EXTRA = _DATA.STORY_EXTRA
STORY_MARKERS = _DATA.STORY_MARKERS
TREASURES = _DATA.TREASURES
WORLD_CHECKS_BY_ID = _DATA.WORLD_CHECKS_BY_ID

logger = logging.getLogger("Pikmin4StandaloneClient")
CLIENT_GOAL = 30
AP_VERSION = {"major": 0, "minor": 6, "build": 8, "class": "Version"}


class _ReceivedItem:
    __slots__ = ("item", "location", "player", "flags")

    def __init__(self, raw: dict[str, Any]):
        self.item = int(raw["item"])
        self.location = int(raw.get("location", 0))
        self.player = int(raw.get("player", 0))
        self.flags = int(raw.get("flags", 0))


def normalize_server_urls(address: str) -> list[str]:
    """Return candidate WebSocket URLs (wss first for remote hosts, ws first for localhost)."""
    raw = (address or "").strip()
    if not raw:
        return []
    if raw.startswith(("ws://", "wss://")):
        return [raw]
    host = raw.split(":", 1)[0].strip("[]").lower()
    is_local = host in ("localhost", "127.0.0.1", "::1")
    return [f"ws://{raw}", f"wss://{raw}"] if is_local else [f"wss://{raw}", f"ws://{raw}"]


def resolve_item_name(item_id: int, item_names_by_id: dict[int, str]) -> str:
    return item_names_by_id.get(item_id) or f"Item {item_id}"


class StandaloneAPClient:
    """Minimal Archipelago 0.6.x WebSocket client feeding the Pluckomp file bridge."""

    game = "Pikmin 4"
    items_handling = 0b111

    def __init__(self, address: str, name: str, bridge_dir: Path, password: str = ""):
        self.address = address
        self.name = name
        self.password = password or ""
        self.bridge_dir = Path(bridge_dir)
        self.uuid = uuid4().hex
        self.seed_name: str | None = None
        self.team: int | None = None
        self.slot: int | None = None
        self.catalog: dict[str, Any] | None = None
        self.items_received: list[_ReceivedItem] = []
        self.server_locations: set[int] = set()
        self.checked_locations: set[int] = set()
        self.player_names: dict[int, str] = {}
        self.item_names: dict[int, str] = {v: k for k, v in ITEM_IDS.items()}
        self.items_synced = False
        self.finished_game = False
        self.stop_event = asyncio.Event()
        self._last_snapshot = None
        self._last_checks: set[int] | None = None
        self._last_tracker = None

    def _build_connect_packet(self) -> dict[str, Any]:
        return {
            "cmd": "Connect",
            "password": self.password,
            "game": self.game,
            "name": self.name,
            "uuid": self.uuid,
            "version": AP_VERSION,
            "items_handling": self.items_handling,
            "tags": ["AP"],
            "slot_data": True,
        }

    def _handle_packet(self, pkg: dict[str, Any]) -> None:
        cmd = pkg.get("cmd")
        if cmd == "RoomInfo":
            self.seed_name = str(pkg.get("seed_name") or "")
        elif cmd == "Connected":
            self.team = int(pkg["team"])
            self.slot = int(pkg["slot"])
            self.catalog = pkg.get("slot_data") if isinstance(pkg.get("slot_data"), dict) else None
            self.checked_locations = {int(x) for x in pkg.get("checked_locations", [])}
            missing = {int(x) for x in pkg.get("missing_locations", [])}
            self.server_locations = self.checked_locations | missing
            for pl in pkg.get("players", []):
                if isinstance(pl, dict) and "slot" in pl:
                    self.player_names[int(pl["slot"])] = str(pl.get("alias") or pl.get("name") or f"P{pl['slot']}")
            self.items_synced = True
            logger.info("Connected to %s as %s (slot %s, team %s)", self.address, self.name, self.slot, self.team)
        elif cmd == "ReceivedItems":
            idx = int(pkg.get("index", 0))
            raw_items = pkg.get("items", [])
            if idx == 0:
                self.items_received = [_ReceivedItem(r) for r in raw_items]
                self.items_synced = True
            else:
                if idx <= len(self.items_received):
                    self.items_received[idx:idx + len(raw_items)] = [_ReceivedItem(r) for r in raw_items]
                else:
                    self.items_received.extend(_ReceivedItem(r) for r in raw_items)
        elif cmd == "RoomUpdate":
            if "checked_locations" in pkg:
                self.checked_locations.update(int(x) for x in pkg["checked_locations"])
        elif cmd == "DataPackage":
            games = (pkg.get("data") or {}).get("games") or {}
            for game_data in games.values():
                for iname, iid in (game_data.get("item_name_to_id") or {}).items():
                    if isinstance(iid, int):
                        self.item_names.setdefault(iid, str(iname))
        elif cmd == "ConnectionRefused":
            errors = pkg.get("errors") or []
            raise RuntimeError(f"Connection refused: {', '.join(map(str, errors))}")

    def _flush_bridge_outputs(self) -> list[dict[str, Any]]:
        if self.slot is None or self.team is None or not self.seed_name or not self.items_synced:
            return []
        outgoing: list[dict[str, Any]] = []
        session = {"seed": self.seed_name, "team": self.team, "slot": self.slot}
        items = [
            {"index": i, "item": it.item, "location": it.location, "player": it.player, "flags": it.flags}
            for i, it in enumerate(self.items_received)
        ]
        snapshot = {"schema_version": SCHEMA_VERSION, "session": session, "items": items}
        if snapshot != self._last_snapshot:
            write_snapshot(self.bridge_dir / "items.json", snapshot)
            write_native_snapshot(self.bridge_dir / "items.native", snapshot)
            notif_lines = ["P4NT1"]
            for i, it in enumerate(self.items_received):
                iname = resolve_item_name(it.item, self.item_names).replace("|", " ").replace("\n", " ").strip()[:48]
                sname = "" if it.player == self.slot else self.player_names.get(it.player, f"P{it.player}")
                sname = str(sname).replace("|", " ").replace("\n", " ").strip()[:32]
                notif_lines.append(f"{i}|{it.flags}|{iname}|{sname}")
            write_text_atomic(self.bridge_dir / "notifications.native", "\n".join(notif_lines) + "\n")
            if isinstance(self.catalog, dict) and self.catalog.get("schema_version") == SCHEMA_VERSION:
                write_native_catalog(
                    self.bridge_dir / "locations.native",
                    session,
                    self.catalog,
                    TREASURES + CANDIDATES + STORY_EXTRA,
                    STORY_MARKERS + SST_STORY,
                    world_checks_by_id=WORLD_CHECKS_BY_ID,
                )
                write_native_treasure_items(self.bridge_dir / "treasure-items.native")
                activity = self.catalog.get("creature_activity", 1)
                if type(activity) is not int or activity not in (0, 1, 2):
                    activity = 1
                write_text_atomic(self.bridge_dir / "game-settings.native", f"P4GS1\n{activity}\n")
                comps = self.catalog.get("story_components") or {}
                rand_red = 1 if isinstance(comps, dict) and comps.get("randomize_red_onion") else 0
                write_text_atomic(self.bridge_dir / "onion-mode.native", f"P4OM1\n{rand_red}\n")
                oatchi_on = 1 if isinstance(comps, dict) and comps.get("oatchi_logic") else 0
                write_text_atomic(self.bridge_dir / "oatchi-mode.native", f"P4OT1\n{oatchi_on}\n")
                raw_order = self.catalog.get("area_order")
                if (isinstance(raw_order, list) and len(raw_order) == 6
                        and all(type(x) is int for x in raw_order) and sorted(raw_order) == [0, 1, 2, 3, 4, 5]):
                    area_order = raw_order
                else:
                    area_order = [0, 1, 2, 3, 4, 5]
                write_text_atomic(self.bridge_dir / "area-order.native",
                                  "P4AO1\n" + " ".join(str(x) for x in area_order) + "\n")
                spark_mode = self.catalog.get("area_sparklium_requirement", 0)
                if type(spark_mode) is not int or spark_mode not in (0, 1):
                    spark_mode = 0
                write_text_atomic(self.bridge_dir / "area-sparklium.native", f"P4AS1\n{spark_mode}\n")
                cave_mode = self.catalog.get("cave_mode")
                if type(cave_mode) is not int or cave_mode not in (0, 1, 2):
                    has_caves = any(t.get("kind") == "cave" for t in self.catalog.get("treasures", []))
                    cave_mode = 1 if has_caves else 0
                dandori_cave_mode = self.catalog.get("dandori_cave_mode", 0)
                if type(dandori_cave_mode) is not int or dandori_cave_mode not in (0, 1, 2):
                    dandori_cave_mode = 0
                write_text_atomic(self.bridge_dir / "cave-mode.native",
                                  f"P4CV1\n{cave_mode}\n{dandori_cave_mode}\n")
                write_text_atomic(
                    self.bridge_dir / "mission-goal.native",
                    goal_message(self.catalog.get("goal"), lang=os.environ.get("P4AP_LANG", "en")) + "\n",
                )
                gtype = self.catalog.get("goal", {}).get("type", "") if isinstance(self.catalog.get("goal"), dict) else ""
                write_text_atomic(self.bridge_dir / "goal-type.native", f"{gtype}\n")
                catalog_out = {"session": session, **self.catalog}
                if "world_check_ids" in catalog_out:
                    catalog_out["world_checks"] = [
                        WORLD_CHECKS_BY_ID[i] for i in catalog_out["world_check_ids"] if i in WORLD_CHECKS_BY_ID
                    ]
                write_snapshot(self.bridge_dir / "catalog.json", catalog_out)
                preset = self.catalog.get("dandori_preset")
                if isinstance(preset, dict):
                    write_snapshot(self.bridge_dir / "dandori-slot-preset.json", preset)
                else:
                    (self.bridge_dir / "dandori-slot-preset.json").unlink(missing_ok=True)
            self._last_snapshot = snapshot

        valid_ids = set(LOCATION_IDS.values())
        native = read_checks(self.bridge_dir / "checks.json", session, valid_ids)
        manual = read_checks(self.bridge_dir / "manual-checks.json", session, valid_ids)
        result = None
        if native is not None or manual is not None:
            result = ((native[0] if native else set()) | (manual[0] if manual else set()), bool(native and native[1]))
        if result is not None:
            checks, _goal = result
            if checks != self._last_checks:
                self.checked_locations.update(checks)
                outgoing.append({"cmd": "LocationChecks", "locations": sorted(checks)})
                self._last_checks = checks.copy()

        goal_config = self.catalog.get("goal") if isinstance(self.catalog, dict) else None
        if isinstance(goal_config, dict) and goal_config.get("type") in EVENT_GOALS:
            reached = bool(result is not None and result[1])
        else:
            reached = goal_reached(goal_config, self.items_received) if isinstance(goal_config, dict) else bool(
                result is not None and result[1]
            )
        if reached and not self.finished_game:
            outgoing.append({"cmd": "StatusUpdate", "status": CLIENT_GOAL})
            self.finished_game = True

        location_names = {v: k for k, v in LOCATION_IDS.items()}
        item_names = {v: k for k, v in ITEM_IDS.items()}
        inv = Counter(it.item for it in self.items_received)
        tracker = {
            "connected": True,
            "session": session,
            "slot_name": self.name,
            "locations": [
                {
                    "id": loc,
                    "name": location_names.get(loc, str(loc)),
                    "category": LOCATION_CATEGORIES.get(loc, "General"),
                    "checked": loc in self.checked_locations,
                }
                for loc in sorted(self.server_locations)
            ],
            "inventory": [
                {"id": iid, "name": item_names.get(iid, str(iid)), "count": cnt}
                for iid, cnt in sorted(inv.items())
            ],
            "goal": goal_config,
            "goal_reached": bool(reached),
            "story_components": self.catalog.get("story_components", {}) if isinstance(self.catalog, dict) else {},
        }
        if tracker != self._last_tracker:
            write_snapshot(self.bridge_dir / "tracker.json", tracker)
            write_snapshot(self.bridge_dir / "tracker-status.json", {"connected": True})
            self._last_tracker = tracker
        return outgoing

    async def run_once(self, url: str) -> None:
        import websockets
        parsed = urlparse(url)
        ssl_ctx = ssl.create_default_context() if parsed.scheme == "wss" else None
        async with websockets.connect(url, ssl=ssl_ctx, max_size=None, ping_interval=30) as ws:
            async def receiver() -> None:
                async for raw in ws:
                    packets = json.loads(raw)
                    if not isinstance(packets, list):
                        continue
                    for pkg in packets:
                        if not isinstance(pkg, dict):
                            continue
                        cmd = pkg.get("cmd")
                        self._handle_packet(pkg)
                        if cmd == "RoomInfo":
                            await ws.send(json.dumps([self._build_connect_packet()]))
                        elif cmd == "Connected":
                            await ws.send(json.dumps([{"cmd": "GetDataPackage", "games": [self.game]}]))

            async def watcher() -> None:
                while not self.stop_event.is_set():
                    try:
                        outgoing = self._flush_bridge_outputs()
                        if outgoing:
                            await ws.send(json.dumps(outgoing))
                    except OSError:
                        logger.exception("Bridge write error")
                    await asyncio.sleep(0.5)

            recv_task = asyncio.create_task(receiver())
            watch_task = asyncio.create_task(watcher())
            stop_task = asyncio.create_task(self.stop_event.wait())
            done, pending = await asyncio.wait(
                [recv_task, watch_task, stop_task],
                return_when=asyncio.FIRST_COMPLETED,
            )
            for task in pending:
                task.cancel()
            for task in done:
                exc = task.exception()
                if exc is not None:
                    raise exc

    async def run(self) -> None:
        urls = normalize_server_urls(self.address)
        if not urls:
            raise ValueError("Missing Archipelago server address")
        last_err: Exception | None = None
        for url in urls:
            try:
                await self.run_once(url)
                return
            except Exception as exc:
                last_err = exc
                if "Connection refused" in str(exc):
                    raise
        if last_err is not None:
            raise last_err


def run_standalone_client(address: str, name: str, bridge_dir: Path, password: str = "") -> None:
    """Blocking entrypoint suitable for running inside a background thread."""
    client = StandaloneAPClient(address, name, bridge_dir, password=password)
    try:
        asyncio.run(client.run())
    finally:
        try:
            write_snapshot(Path(bridge_dir) / "tracker-status.json", {"connected": False})
        except OSError:
            pass
