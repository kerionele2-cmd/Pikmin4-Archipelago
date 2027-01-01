"""Launch the Pluckomp AP prototype with a separate profile and bridge directory."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

ROOT = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[1]
)
CONFIG = ROOT / "config.local.json"


def launcher_state(phase: str, bridge: Path | None = None) -> None:
    target = os.environ.get("P4AP_LAUNCHER_STATE")
    if target:
        path = Path(target)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps({"phase": phase, "bridge": str(bridge) if bridge else None}), encoding="utf-8")
        temporary.replace(path)


def stop_requested() -> bool:
    path = os.environ.get("P4AP_LAUNCHER_STOP")
    return bool(path and Path(path).exists())


def background_flags() -> dict:
    if os.name == "nt" and os.environ.get("P4AP_LAUNCHER_STATE"):
        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {}


def shader_translator(config: dict) -> Path:
    names = ("pluckomp_xlate.exe", "pluckomp_xlate") if os.name == "nt" else ("pluckomp_xlate", "pluckomp_xlate.exe")
    game_dir = Path(config["game"]).resolve().parent
    candidates = [game_dir / name for name in names]
    for parent in Path(config["exefs"]).resolve().parents:
        if (parent / "current.txt").is_file():
            candidates.extend(parent / "game" / name for name in names)
    for path in candidates:
        if path.is_file():
            return path
    raise SystemExit("Falta pluckomp_xlate. Repara la instalación de Pluckomp 0.4.0 y vuelve a enlazar la copia de prueba.")


def seed_signature(config: dict) -> str:
    keys = ("name", "area_scope", "goal", "treasure_goal_percentage", "area_goal_percentage", "creature_activity", "randomizer", "area_unlocks",
            "include_olimar", "include_caves", "include_command_post", "creaturesanity", "individual_cave_keys", "story_logic",
            "story_components", "randomize_onions", "onion_logic", "randomize_red_onion", "flarlic_logic", "rescue_logic", "oatchi_logic", "include_night", "surface_treasures",
            "pass_placement", "key_placement", "story_placement", "token_placement",
            "auto_checks", "exploration_checks", "wild_pikmin_checks", "sparklium_checks", "dandori_preset", "dandori_yaml")
    return hashlib.sha256(json.dumps({key: config.get(key) for key in keys}, sort_keys=True).encode()).hexdigest()


def prompt(label: str, default: str = "") -> str:
    answer = input(f"{label}{f' [{default}]' if default else ''}: ").strip().strip('"')
    return answer or default


def setup() -> dict:
    install = Path(prompt("Carpeta de Pluckomp", r"C:\Recomp Library\pluckomp"))
    ap = Path(prompt("Carpeta del código fuente de Archipelago"))
    python = Path(prompt("Python del entorno de Archipelago", sys.executable))
    name = prompt("Nombre del slot", "PikminTester")
    server = prompt("Servidor AP (local o dirección remota)", "local")
    scope = prompt("Áreas (first_two, first_three, all_areas)", "first_three")
    if scope not in {"first_two", "first_three", "all_areas"}:
        raise SystemExit("Selección de áreas desconocida")
    goal = prompt("Objetivo (treasure_hunt, unlock_areas, expand_field)", "treasure_hunt")
    randomizer = prompt("Randomizer (multiworld, local_progression)", "multiworld")
    if goal not in {"treasure_hunt", "unlock_areas", "expand_field"} or randomizer not in {"multiworld", "local_progression"}:
        raise SystemExit("Objetivo o randomizer desconocido")
    try:
        percentage = int(prompt("Porcentaje para treasure_hunt (10-100)", "50"))
    except ValueError:
        raise SystemExit("El porcentaje debe ser un número entero") from None
    if not 10 <= percentage <= 100:
        raise SystemExit("El porcentaje debe estar entre 10 y 100")
    extras = {key: input(f"¿Incluir {label}? [s/N]: ").strip().lower() == "s" for key, label in (
        ("include_olimar", "Olimar"), ("include_caves", "cuevas"),
        ("include_command_post", "puesto de rescate"))}
    extras["individual_cave_keys"] = extras["include_caves"] and input(
        "¿Usar llaves individuales de cuevas? [s/N]: ").strip().lower() == "s"
    extras["story_logic"] = goal == "expand_field" or input(
        "¿Activar lógica de historia? [s/N]: ").strip().lower() == "s"
    area_unlocks = prompt("Acceso a áreas (individual, progressive)", "individual")
    if area_unlocks not in {"individual", "progressive"}:
        raise SystemExit("Acceso a áreas desconocido")
    game_name = "pluckomp-ap.exe" if os.name == "nt" else "pluckomp-ap"
    game = ROOT / "build" / "pluckomp-ap-test" / game_name
    extract = install / "work" / "extract" / "0100B7C00933A800" / "v327680"
    for path in (install / "current.txt", ap / "CommonClient.py", python, game,
                 extract / "exefs", extract / "romfs"):
        if not path.exists():
            raise SystemExit(f"No existe: {path}")
    if (install / "current.txt").read_text().strip() != "0.4.0":
        raise SystemExit("Se requiere Pluckomp 0.4.0")
    subprocess.run([sys.executable, str(ROOT / "tools" / "build_world.py")], check=True)
    destination = ap / "custom_worlds" / "pikmin4.apworld"
    source = ROOT / "dist" / "pikmin4.apworld"
    if destination.exists() and destination.read_bytes() != source.read_bytes():
        if input(f"¿Reemplazar {destination}? [s/N]: ").strip().lower() != "s":
            raise SystemExit("Configuración cancelada")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)
    config = {"ap_root": str(ap.resolve()), "python": str(python.resolve()), "name": name,
              "server": server, "area_scope": scope, "game": str(game), "exefs": str((extract / "exefs").resolve()),
              "romfs": str((extract / "romfs").resolve()), "goal": goal,
              "treasure_goal_percentage": percentage, "randomizer": randomizer,
              "area_unlocks": area_unlocks, **extras}
    CONFIG.write_text(json.dumps(config, indent=2), encoding="utf-8")
    return config


def local_seed(config: dict, new_seed: bool) -> Path:
    if not new_seed and config.get("local_multidata"):
        existing = Path(config["local_multidata"])
        if existing.is_file():
            if config.get("seed_signature") != seed_signature(config):
                raise SystemExit("Las opciones cambiaron. Crea una partida nueva con --new-seed.")
            return existing
    seeds = ROOT / "build" / "local-seeds"
    seeds.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="seed-", dir=seeds))
    players = folder / "Players"
    output = folder / "output"
    players.mkdir()
    output.mkdir()
    # JSON is valid YAML and avoids a launcher dependency on PyYAML.
    dandori = {}
    if config.get("dandori_preset"):
        try:
            from .dandori_preset import yaml_options
        except ImportError:
            from dandori_preset import yaml_options
        dandori = config.get("dandori_yaml") or yaml_options({})
    (players / "Pikmin4.yaml").write_text(json.dumps({"name": config["name"], "game": "Pikmin 4",
        "Pikmin 4": {"area_scope": config.get("area_scope", "first_three"),
                     "goal": config.get("goal", "treasure_hunt"),
                     "creature_activity": config.get("creature_activity", "normal"),
                     "treasure_goal_percentage": config.get("treasure_goal_percentage", 50),
                     "area_goal_percentage": config.get("area_goal_percentage", 100),
                     "randomizer": config.get("randomizer", "multiworld"),
                      "area_unlocks": config.get("area_unlocks", "individual"),
                      **{key: config.get(key, False) for key in
                         ("include_olimar", "include_caves", "include_command_post", "creaturesanity", "individual_cave_keys", "story_logic",
                          "exploration_checks", "wild_pikmin_checks")},
                     **({key: config.get(key, False) for key in
                         ("story_components", "onion_logic", "randomize_red_onion", "flarlic_logic", "rescue_logic",
                          "oatchi_logic", "include_night", "surface_treasures")}
                        | {"randomize_onions": config.get("randomize_onions", "all_except_red")}
                        if config.get("story_components") else {}),
                     **{key: config[key] for key in ("pass_placement", "key_placement",
                                                      "story_placement", "token_placement") if key in config},
                     **({"auto_checks": True} if config.get("auto_checks") else {}), **dandori}}), encoding="utf-8")
    subprocess.run([config["python"], "Generate.py", "--player_files_path", str(players),
                    "--outputpath", str(output)], cwd=config["ap_root"], check=True, **background_flags())
    archives = list(output.glob("*.zip"))
    if len(archives) != 1:
        raise SystemExit("No se encontró una única partida generada")
    with ZipFile(archives[0]) as archive:
        files = [name for name in archive.namelist() if name.endswith(".archipelago")]
        if len(files) != 1:
            raise SystemExit("El ZIP no contiene un único archivo de partida")
        multidata = folder / Path(files[0]).name
        multidata.write_bytes(archive.read(files[0]))
    config["local_multidata"] = str(multidata)
    config["seed_signature"] = seed_signature(config)
    CONFIG.write_text(json.dumps(config, indent=2), encoding="utf-8")
    return multidata


def stop_server(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    try:
        process.stdin.write("/save\n/exit\n")
        process.stdin.flush()
        process.wait(timeout=15)
    except (BrokenPipeError, OSError, subprocess.TimeoutExpired):
        process.terminate()
        process.wait(timeout=10)


def launch(config: dict, new_seed: bool = False) -> None:
    # An older launcher window may still hold the previous default path.
    game_dir = ROOT / "build" / "pluckomp-ap-test"
    current = game_dir / ("pluckomp-ap.exe" if os.name == "nt" else "pluckomp-ap")
    previous = { (game_dir / name).resolve() for name in ("pluckomp.exe", "pluckomp-floral.exe", "pluckomp") }
    if Path(config["game"]).resolve() in previous and current.is_file():
        config = {**config, "game": str(current)}
    translator = shader_translator(config)
    if new_seed and config["server"] != "local":
        raise SystemExit("--new-seed solo está disponible para partidas locales")
    build = ROOT / "build"
    sessions = build / "sessions"
    sessions.mkdir(parents=True, exist_ok=True)
    bridge = Path(tempfile.mkdtemp(prefix="session-", dir=sessions))
    launcher_state("preparing", bridge)
    server_process = None
    server_address = config["server"]
    profile_identity = server_address + "\0" + config["name"]
    if server_address == "local":
        multidata = local_seed(config, new_seed)
        profile_identity += "\0" + str(multidata)
        server_address = "127.0.0.1:38281"
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", 38281))
            except OSError:
                raise SystemExit("El puerto local 38281 está ocupado")
        server_process = subprocess.Popen([config["python"], "MultiServer.py", str(multidata),
            "--host", "127.0.0.1", "--port", "38281", "--savefile", str(multidata.with_suffix(".apsave"))],
            cwd=config["ap_root"], stdin=subprocess.PIPE, text=True, **background_flags())
        deadline = time.monotonic() + 30
        while True:
            if server_process.poll() is not None or time.monotonic() > deadline:
                stop_server(server_process)
                raise SystemExit("El servidor local no pudo arrancar")
            try:
                with socket.create_connection(("127.0.0.1", 38281), timeout=0.5):
                    break
            except OSError:
                time.sleep(0.25)
    env = os.environ.copy()
    env["PYTHONPATH"] = config.get("ap_root", "")
    env["SKIP_REQUIREMENTS_UPDATE"] = "1"
    env["P4AP_BRIDGE_DIR"] = str(bridge)
    try:
        from tools.i18n import resolve_lang
    except ImportError:
        from i18n import resolve_lang
    env["P4AP_LANG"] = resolve_lang(config.get("language", "auto"))
    if os.environ.get("P4AP_LAUNCHER_STATE"):
        env["P4AP_HEADLESS_CLIENT"] = "1"
    use_standalone = (
        server_address != "127.0.0.1:38281"
        or getattr(sys, "frozen", False)
        or not (ROOT / "client" / "pikmin4_client.py").is_file()
        or not config.get("ap_root")
        or not Path(config["ap_root"]).joinpath("CommonClient.py").is_file()
        or not config.get("python")
        or not Path(config["python"]).is_file()
    )
    client = None
    client_thread = None
    client_error: list[str] = []
    if use_standalone:
        import threading
        if str(ROOT / "client") not in sys.path:
            sys.path.insert(0, str(ROOT / "client"))
        from standalone_client import run_standalone_client

        def _run_ws() -> None:
            try:
                run_standalone_client(
                    server_address,
                    config["name"],
                    bridge,
                    password=os.environ.get("P4AP_SERVER_PASSWORD", ""),
                )
            except Exception as exc:
                client_error.append(str(exc))
                print(f"[Standalone AP Client] Error: {exc}", flush=True)

        client_thread = threading.Thread(target=_run_ws, daemon=True)
        client_thread.start()
    else:
        try:
            client = subprocess.Popen([config["python"], str(ROOT / "client" / "pikmin4_client.py"),
                                       "--connect", server_address, "--name", config["name"],
                                       "--bridge-dir", str(bridge)], cwd=config["ap_root"], env=env, **background_flags())
        except OSError:
            stop_server(server_process)
            raise
    try:
        launcher_state("connecting", bridge)
        deadline = time.monotonic() + 90
        while not (bridge / "items.native").exists():
            if stop_requested():
                return
            if client_thread is not None and not client_thread.is_alive():
                detail = client_error[0] if client_error else "connection closed"
                raise SystemExit(f"Standalone AP client stopped: {detail}")
            if client is not None and client.poll() is not None:
                raise SystemExit(f"El cliente terminó con código {client.returncode}. Consulta Registro para ver el error de Python o del servidor.")
            if time.monotonic() > deadline:
                raise SystemExit("Se agotó el tiempo de conexión. Consulta Registro y comprueba el servidor y el puerto de la sala.")
            time.sleep(0.25)
        if stop_requested():
            return
        session = json.loads((bridge / "items.json").read_text(encoding="utf-8"))["session"]
        profile_identity += "\0" + json.dumps(session, sort_keys=True, ensure_ascii=True)
        profile_key = hashlib.sha256(profile_identity.encode()).hexdigest()[:16]
        profile = build / "profiles" / profile_key
        selected = os.environ.get("P4AP_SELECTED_PROFILE")
        if selected and selected != profile_key:
            raise SystemExit("La sala pertenece a otra seed. Selecciona la partida correspondiente.")
        profile.mkdir(parents=True, exist_ok=True)
        (profile / "p4ap-profile.json").write_text(json.dumps({
            "server": config["server"], "name": config["name"], "session": session
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        journal = profile / "p4ap"
        journal.mkdir(exist_ok=True)
        game_env = {**env, "PLUCKOMP_XLATE": str(translator),
                    "P4AP_APPLY_AREA_PASSES": "1", "P4AP_TREASURE_SHUFFLE": "1",
                    "P4AP_JOURNAL_DIR": str(journal),
                    "P4AP_SAVE_LAYOUT": "1",
                    "P4AP_SKIP_FIRST_DAY": "1" if config.get("qol_skip_first_day", True) else "0",
                    **({"P4AP_SLOT_NAME": config["name"].strip()} if config.get("name", "").strip() else {})}
        map_dir = profile / "p4ap-maps"
        pak_ready = (map_dir / "mission.pak").is_file()
        goal_file = bridge / "mission-goal.native"
        # Wait briefly for standalone_client/pikmin4_client to finish writing mission-goal.native
        # right after items.native appears so brand-new seeds always get mission.pak on boot #1.
        goal_deadline = time.monotonic() + 5.0
        while not goal_file.is_file() and time.monotonic() < goal_deadline:
            if stop_requested():
                return
            time.sleep(0.1)
        if goal_file.is_file():
            try:
                try:
                    from tools.build_pak_patch import build_mission_pak
                except ImportError:
                    from build_pak_patch import build_mission_pak
                goal_text = goal_file.read_text(encoding="utf-8").strip()
                build_mission_pak(Path(config["romfs"]), map_dir, goal_text)
                pak_ready = (map_dir / "mission.pak").is_file()
            except (OSError, ValueError) as exc:
                print(f"Aviso: no se pudo generar mission.pak ({exc}).", flush=True)
                pak_ready = (map_dir / "mission.pak").is_file()
        slot_preset = bridge / "dandori-slot-preset.json"
        button_style = str(config.get("button_style", "nintendo")).strip().lower()
        if button_style not in ("nintendo", "ps5", "ps4", "xbox"):
            button_style = "nintendo"
        seed_speed = str(config.get("qol_fast_seeds", "10x")).strip().lower()
        if seed_speed not in ("vanilla", "4x", "10x"):
            seed_speed = "10x"
        oatchi_carry_speed = str(config.get("qol_oatchi_carry_speed", "2x")).strip().lower()
        if oatchi_carry_speed not in ("vanilla", "2x", "4x"):
            oatchi_carry_speed = "2x"
        skip_tutorials = bool(config.get("qol_skip_tutorials", True))
        skip_cutscenes = bool(config.get("qol_skip_cutscenes", True))
        skip_chatter = bool(config.get("qol_skip_chatter", True))
        no_creature_sparklium = bool(config.get("qol_no_creature_sparklium", True))
        use_maps = slot_preset.is_file()
        maps_ready = False
        try:
            launcher_state("preparing", bridge)
            try:
                from tools.build_seed_maps import build_seed_maps
            except ImportError:
                from build_seed_maps import build_seed_maps
            seed_name = str(session.get("seed", "")) or "buttons"
            build_seed_maps(
                romfs=Path(config["romfs"]),
                preset_path=slot_preset if use_maps else None,
                seed=seed_name,
                output_dir=map_dir,
                button_style=button_style,
                seed_speed=seed_speed,
                skip_tutorials=skip_tutorials,
                skip_cutscenes=skip_cutscenes,
                skip_chatter=skip_chatter,
                no_creature_sparklium=no_creature_sparklium,
                oatchi_carry_speed=oatchi_carry_speed,
            )
            maps_ready = (map_dir / "maps.utoc").is_file() and (map_dir / "maps.ucas").is_file()
        except Exception as exc:
            print(f"Aviso: no se pudieron generar los mapas/botones ({exc}). Se usarán los originales.", flush=True)
        if pak_ready or maps_ready:
            game_env["P4AP_MAP_DIR"] = str(map_dir)
        if pak_ready:
            game_env["P4AP_PAK_PATCH"] = "1"
        launcher_state("playing", bridge)
        game = subprocess.Popen([config["game"], "--exefs", config["exefs"], "--romfs", config["romfs"],
                                 "--profile", str(profile)], cwd=Path(config["game"]).parent, env=game_env)
        try:
            while game.poll() is None:
                if stop_requested():
                    game.terminate()
                    game.wait(timeout=15)
                    break
                time.sleep(0.25)
            if game.returncode and not stop_requested():
                raise SystemExit(f"Pluckomp terminó con código {game.returncode}")
        finally:
            if game.poll() is None:
                game.terminate()
                game.wait(timeout=15)
    finally:
        if client is not None and client.poll() is None:
            client.terminate()
            client.wait(timeout=10)
        stop_server(server_process)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setup", action="store_true", help="Configurar rutas y servidor")
    parser.add_argument("--new-seed", action="store_true", help="Crear otra partida local")
    args = parser.parse_args()
    if args.setup or not CONFIG.exists():
        config = setup()
    else:
        config = json.loads(CONFIG.read_text(encoding="utf-8"))
    try:
        launch(config, args.new_seed)
    finally:
        launcher_state("stopped")


if __name__ == "__main__":
    main()
