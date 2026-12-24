"""Run a local AP server/client smoke test against a generated multidata file."""

import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
RUN_AP_SCRIPT = ("import unittest,runpy,sys; p=sys.argv[1]; sys.argv=sys.argv[1:]; "
                 "runpy.run_path(p,run_name='__main__')")


def wait_for_snapshot(path: Path, predicate, processes, timeout: float = 30) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if any(process.poll() is not None for process in processes):
            raise RuntimeError("A subprocess exited before the test completed")
        try:
            snapshot = json.loads(path.read_text(encoding="utf-8"))
            if predicate(snapshot):
                return snapshot
        except (FileNotFoundError, ValueError):
            pass
        time.sleep(0.2)
    raise TimeoutError(f"Timed out waiting for {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ap-root", type=Path, required=True)
    parser.add_argument("--multidata", type=Path, required=True)
    parser.add_argument("--location", type=lambda value: int(value, 0), default=0x504B4100,
                        help="Location ID to report through the simulated game")
    parser.add_argument("--verify-goal", action="store_true", help="Report all catalog checks and verify goal status")
    parser.add_argument("--manual", action="store_true", help="Exercise the tracker manual-check channel")
    args = parser.parse_args()
    ap_root = args.ap_root.resolve()
    multidata = args.multidata.resolve()
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join((str(ap_root), str(ROOT / "client")))
    env["AP_TEST_WORLDS"] = "pikmin4"
    env["SKIP_REQUIREMENTS_UPDATE"] = "1"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with tempfile.TemporaryDirectory() as folder:
        bridge = Path(folder)
        processes = []
        with (bridge / "server.log").open("w", encoding="utf-8") as server_log, \
                (bridge / "client.log").open("w", encoding="utf-8") as client_log:
            try:
                server = subprocess.Popen(
                    [sys.executable, "-c", RUN_AP_SCRIPT, "MultiServer.py", str(multidata),
                     "--host", "127.0.0.1", "--port", str(port), "--disable_save"],
                    cwd=ap_root, env=env, stdout=server_log, stderr=subprocess.STDOUT)
                processes.append(server)
                time.sleep(1)
                client = subprocess.Popen(
                    [sys.executable, "-c", RUN_AP_SCRIPT, str(ROOT / "client" / "pikmin4_client.py"),
                     "--connect", f"127.0.0.1:{port}", "--name", "PikminTester", "--bridge-dir", str(bridge)],
                    cwd=ap_root, env=env, stdout=client_log, stderr=subprocess.STDOUT,
                    stdin=subprocess.DEVNULL)
                processes.append(client)
                initial = wait_for_snapshot(bridge / "items.json", lambda _: True, processes)
                locations = [args.location]
                if args.verify_goal:
                    catalog = wait_for_snapshot(bridge / "catalog.json", lambda _: True, processes)
                    locations = [0x504B4100] + [entry["id"] for entry in catalog["treasures"]]
                checks = {"schema_version": 1, "session": initial["session"],
                          "checked_locations": locations, "goal": False}
                channel = "manual-checks.json" if args.manual else "checks.json"
                (bridge / channel).write_text(json.dumps(checks), encoding="utf-8")
                wait_for_snapshot(bridge / "items.json", lambda data: len(data["items"]) > len(initial["items"]),
                                  processes)
                tracker = wait_for_snapshot(
                    bridge / "tracker.json",
                    lambda data: any(row["id"] == locations[0] and row["checked"] for row in data["locations"]),
                    processes)
                assert tracker["connected"] and isinstance(tracker["inventory"], list)
                if args.verify_goal:
                    deadline = time.monotonic() + 30
                    while time.monotonic() < deadline:
                        server_log.flush()
                        if "has completed their goal" in (bridge / "server.log").read_text(encoding="utf-8", errors="replace"):
                            break
                        time.sleep(0.2)
                    else:
                        raise TimeoutError("Server did not report goal completion")
                print("OK: client connected, reported a check, received an item, and updated the tracker.")
            except Exception:
                server_log.flush()
                client_log.flush()
                for name in ("server.log", "client.log"):
                    print(f"--- {name} ---\n{(bridge / name).read_text(encoding='utf-8', errors='replace')[-5000:]}")
                raise
            finally:
                for process in reversed(processes):
                    process.terminate()
                for process in processes:
                    process.wait(timeout=10)


if __name__ == "__main__":
    main()
