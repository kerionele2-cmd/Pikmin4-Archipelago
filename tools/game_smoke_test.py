"""Verify the title-screen prototype with a local AP server and test executable."""

import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

from smoke_test import ROOT, RUN_AP_SCRIPT, wait_for_snapshot


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("ap-root", "multidata", "game-exe", "exefs", "romfs"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    ap_root = args.ap_root.resolve()
    env = os.environ.copy()
    env.update(PYTHONPATH=os.pathsep.join((str(ap_root), str(ROOT / "client"))),
               AP_TEST_WORLDS="pikmin4", SKIP_REQUIREMENTS_UPDATE="1")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder)
        bridge = temp / "bridge"
        profile = temp / "profile"
        profile.mkdir()
        journal = profile / "p4ap"
        journal.mkdir()
        processes = []
        with (temp / "server.log").open("w", encoding="utf-8") as server_log, \
                (temp / "client.log").open("w", encoding="utf-8") as client_log, \
                (temp / "game.log").open("w", encoding="utf-8") as game_log:
            try:
                processes.append(subprocess.Popen(
                    [sys.executable, "-c", RUN_AP_SCRIPT, "MultiServer.py", str(args.multidata.resolve()),
                     "--host", "127.0.0.1", "--port", str(port), "--disable_save"],
                    cwd=ap_root, env=env, stdout=server_log, stderr=subprocess.STDOUT))
                time.sleep(1)
                processes.append(subprocess.Popen(
                    [sys.executable, "-c", RUN_AP_SCRIPT, str(ROOT / "client" / "pikmin4_client.py"),
                     "--connect", f"127.0.0.1:{port}", "--name", "PikminTester", "--bridge-dir", str(bridge)],
                    cwd=ap_root, env=env, stdin=subprocess.DEVNULL, stdout=client_log, stderr=subprocess.STDOUT))
                initial = wait_for_snapshot(bridge / "items.json", lambda _: True, processes)
                game_env = {**env, "P4AP_BRIDGE_DIR": str(bridge), "P4AP_APPLY_AREA_PASSES": "1",
                            "P4AP_JOURNAL_DIR": str(journal)}
                subprocess.run([str(args.game_exe.resolve()), "--exefs", str(args.exefs.resolve()),
                                "--romfs", str(args.romfs.resolve()), "--profile", str(profile),
                                "--null-gfx", "--frames", "600"], env=game_env, cwd=temp,
                               stdout=game_log, stderr=subprocess.STDOUT, check=True, timeout=180)
                checks = json.loads((bridge / "checks.json").read_text(encoding="utf-8"))
                game_log.flush()
                if "p4ap: experimental area-pass adapter installed" not in (temp / "game.log").read_text(
                        encoding="utf-8", errors="replace"):
                    raise AssertionError("Area-pass adapter was not installed")
                if 0x504B4100 not in checks["checked_locations"]:
                    raise AssertionError("Title-screen check was not emitted")
                if json.loads((journal / "checks.json").read_text(encoding="utf-8")) != checks:
                    raise AssertionError("Profile journal differs from published checks")
                wait_for_snapshot(bridge / "items.json", lambda data: len(data["items"]) > len(initial["items"]),
                                  processes)
                print("OK: area adapter installed, title event reached AP, and an item returned.")
            except Exception:
                for stream in (server_log, client_log, game_log):
                    stream.flush()
                for name in ("server.log", "client.log", "game.log"):
                    print(f"--- {name} ---\n{(temp / name).read_text(encoding='utf-8', errors='replace')[-3000:]}")
                raise
            finally:
                for process in reversed(processes):
                    process.terminate()
                for process in processes:
                    process.wait(timeout=10)


if __name__ == "__main__":
    main()
