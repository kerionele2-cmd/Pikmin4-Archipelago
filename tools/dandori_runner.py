"""Prepare an isolated Dandori Desktop checkout with preset loading."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from uuid import uuid4
from zipfile import ZipFile

from dandori_preset import DEFAULTS, validate
from dandori_rules import prepare_settings, runner_settings
from import_dandori_catalog import ROOT, DANDORI, COMMIT

RUNNER = ROOT / "build/dandori-runner"
USER_DATA = ROOT / "build/dandori-runner-data"
BUNDLE = RUNNER / ".webpack/x64"


def prepare():
    revision = subprocess.check_output(["git", "-C", str(DANDORI), "rev-parse", "--short", "HEAD"],
                                       text=True).strip()
    if revision != COMMIT:
        raise SystemExit(f"Expected Dandori {COMMIT}, found {revision}")
    if not RUNNER.exists():
        shutil.copytree(DANDORI, RUNNER, ignore=shutil.ignore_patterns(".git", "node_modules", "out"))
    main = RUNNER / "src/main.js"
    preload = RUNNER / "src/preload.js"
    context = RUNNER / "src/components/RandomiserContext.jsx"
    page = RUNNER / "src/pages/Randomiser.jsx"
    source = main.read_text(encoding="utf-8")
    if "p4ap-preset" not in source:
        anchor = "const CONFIG_PATH ="
        if source.count(anchor) != 1:
            raise SystemExit("Unexpected Dandori main source")
        source = source.replace(anchor, """if (process.env.P4AP_DANDORI_USER_DATA) {
    app.setPath('userData', process.env.P4AP_DANDORI_USER_DATA);
}
ipcMain.handle('p4ap-preset', () => {
    const path = process.env.P4AP_DANDORI_PRESET;
    return path ? JSON.parse(readFileSync(path, 'utf-8')) : {};
});

const CONFIG_PATH =""", 1)
        main.write_text(source, encoding="utf-8")
    source = main.read_text(encoding="utf-8")
    if "P4AP_DANDORI_SMOKE" not in source:
        anchor = "app.on('ready', createWindow);"
        if source.count(anchor) != 1:
            raise SystemExit("Unexpected Dandori startup source")
        main.write_text(source.replace(anchor, """if (process.env.P4AP_DANDORI_SMOKE) {
    app.whenReady().then(() => {
        const preset = JSON.parse(readFileSync(process.env.P4AP_DANDORI_PRESET, 'utf-8'));
        writeFileSync(process.env.P4AP_DANDORI_SMOKE, JSON.stringify({ loaded: true, keys: Object.keys(preset).length }));
        app.exit(0);
    });
} else {
    app.on('ready', createWindow);
}""", 1), encoding="utf-8")
    source = main.read_text(encoding="utf-8")
    old_smoke = """    app.whenReady().then(() => {
        const preset = JSON.parse(readFileSync(process.env.P4AP_DANDORI_PRESET, 'utf-8'));
        writeFileSync(process.env.P4AP_DANDORI_SMOKE, JSON.stringify({ loaded: true, keys: Object.keys(preset).length }));
        app.exit(0);
    });"""
    if old_smoke in source:
        source = source.replace(old_smoke, """    app.whenReady().then(async () => {
        const preset = JSON.parse(readFileSync(process.env.P4AP_DANDORI_PRESET, 'utf-8'));
        const window = new BrowserWindow({ show: false, webPreferences: {
            preload: MAIN_WINDOW_PRELOAD_WEBPACK_ENTRY, nodeIntegration: true
        }});
        try {
            await window.loadURL(MAIN_WINDOW_WEBPACK_ENTRY);
            writeFileSync(process.env.P4AP_DANDORI_SMOKE, JSON.stringify({
                loaded: true, renderer: true, keys: Object.keys(preset).length
            }));
            app.exit(0);
        } catch (error) {
            writeFileSync(process.env.P4AP_DANDORI_SMOKE, JSON.stringify({ loaded: false, error: String(error) }));
            app.exit(1);
        }
    });""", 1)
        main.write_text(source, encoding="utf-8")
    source = main.read_text(encoding="utf-8")
    batch_anchor = "} else {\n    app.on('ready', createWindow);\n}"
    if "P4AP_BATCH_JOB" not in source:
        if batch_anchor not in source:
            raise SystemExit("Unexpected Dandori startup branch")
        source = source.replace(batch_anchor, """} else if (process.env.P4AP_BATCH_JOB) {
    app.whenReady().then(async () => {
        const job = JSON.parse(readFileSync(process.env.P4AP_BATCH_JOB, 'utf-8'));
        const finish = (ok, message) => {
            writeFileSync(job.result, JSON.stringify({ ok, message }));
            app.exit(ok ? 0 : 1);
        };
        try {
            config.gameDir = job.gameDir;
            const maps = await new Promise((resolve, reject) => {
                const timer = setTimeout(() => reject(new Error('Map enumeration timed out')), 120000);
                readMaps(true, { send: (channel, data) => {
                    if (channel === 'getMaps') { clearTimeout(timer); resolve(data.maps); }
                    else console.log(channel, data);
                }});
            });
            if (!maps.length) throw new Error('No maps found');
            const { randomiser } = await import('./genEditing/randomiser');
            const error = await randomiser({ ...job.preset, maps });
            if (error) throw new Error('Failed: ' + (error.failed || 'unknown'));
            finish(true, job.gameDir);
        } catch (error) {
            finish(false, String(error.stack || error));
        }
    });
} else {
    app.on('ready', createWindow);
}""", 1)
        source = source.replace("if (!config.disableAutoUpdate) updateElectronApp();",
                                "if (!config.disableAutoUpdate && !process.env.P4AP_BATCH_JOB) updateElectronApp();", 1)
        source = source.replace("if (config.encoderDir) {",
                                "if (config.encoderDir && !process.env.P4AP_BATCH_JOB) {", 1)
        main.write_text(source, encoding="utf-8")
    source = main.read_text(encoding="utf-8")
    devtools = "if (!app.isPackaged) mainWindow.webContents.openDevTools();"
    if devtools in source:
        main.write_text(source.replace(devtools,
            "if (!app.isPackaged && !process.env.P4AP_DANDORI_PRESET) mainWindow.webContents.openDevTools();", 1),
            encoding="utf-8")
    source = preload.read_text(encoding="utf-8")
    if "getP4APPreset" not in source:
        anchor = "        getConfig: () =>"
        if source.count(anchor) != 1:
            raise SystemExit("Unexpected Dandori preload source")
        preload.write_text(source.replace(anchor, "        getP4APPreset: () => ipcRenderer.invoke('p4ap-preset'),\n" + anchor, 1),
                           encoding="utf-8")
    source = context.read_text(encoding="utf-8")
    if "getP4APPreset" not in source:
        anchor = "    useEffect(() => {"
        if anchor not in source:
            raise SystemExit("Unexpected Dandori context source")
        context.write_text(source.replace(anchor, """    useEffect(() => {
        window.electron.ipcRenderer.getP4APPreset()
            .then(preset => setState(previous => ({ ...previous, ...preset })))
            .catch(error => console.error('Could not load AP preset', error));
    }, []);

""" + anchor, 1), encoding="utf-8")
    source = page.read_text(encoding="utf-8")
    old = "setState({ ...state, maps: message.maps })"
    if old in source:
        page.write_text(source.replace(old, "setState(previous => ({ ...previous, maps: message.maps }))", 1),
                        encoding="utf-8")
    branding = {
        "src/index.html": (("<title>Dandori Desktop</title>", "<title>Pikmin 4 AP Randomizer</title>"),),
        "src/pages/Splashscreen.jsx": ((">Dandori Desktop</h2>", ">Pikmin 4 AP Randomizer</h2>"),),
        "src/utils/createMenu.js": (
            ("title: 'Dandori Desktop'", "title: 'Pikmin 4 AP Randomizer'"),
            ("name: 'Dandori Desktop'", "name: 'Pikmin 4 AP Randomizer'"),
            ("label: 'Support Dandori Desktop'", "label: 'Apoyar proyecto original'"),
            ("label: 'Randomiser'", "label: 'Generador de mapas'"),
            ("if (!app.isPackaged) randoWindow.openDevTools();",
             "if (!app.isPackaged && !process.env.P4AP_DANDORI_PRESET) randoWindow.openDevTools();"),
        ),
        "src/pages/Randomiser.jsx": (
            ("                Randomiser\n", "                Generador de mapas\n"),
            ("                Randomise\n", "                Generar cambios\n"),
        ),
    }
    for relative, replacements in branding.items():
        path = RUNNER / relative
        source = path.read_text(encoding="utf-8")
        updated = source
        for old, new in replacements:
            updated = updated.replace(old, new)
        if updated != source:
            path.write_text(updated, encoding="utf-8")
    USER_DATA.mkdir(parents=True, exist_ok=True)
    config = USER_DATA / "config.json"
    if not config.exists():
        config.write_text(json.dumps({"disableAutoUpdate": True}), encoding="utf-8")
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm:
        raise SystemExit("Node.js y npm son necesarios para preparar Dandori.")
    if not (RUNNER / "node_modules/.bin/electron-forge.cmd").exists():
        subprocess.run([npm, "ci", "--no-audit", "--no-fund"], cwd=RUNNER, check=True)
    electron = RUNNER / "node_modules/electron"
    if not (electron / "dist/electron.exe").exists():
        cache = Path(os.environ.get("LOCALAPPDATA", "")) / "electron/Cache"
        archives = list(cache.glob("*/electron-v41.0.0-win32-x64.zip"))
        if archives:
            with ZipFile(archives[0]) as archive:
                archive.extractall(electron / "dist")
            (electron / "path.txt").write_text("electron.exe", encoding="utf-8")
        else:
            node = shutil.which("node")
            if not node:
                raise SystemExit("Node.js es necesario para instalar Electron.")
            subprocess.run([node, str(electron / "install.js")], cwd=RUNNER, check=True)
        if not (electron / "dist/electron.exe").exists():
            raise SystemExit("No se pudo preparar Electron para Dandori.")
    return npm


def build_bundle(npm):
    main = BUNDLE / "main/index.js"
    sources = [RUNNER / "src/main.js", RUNNER / "src/preload.js",
               RUNNER / "src/components/RandomiserContext.jsx", RUNNER / "src/pages/Randomiser.jsx",
               RUNNER / "src/index.html", RUNNER / "src/pages/Splashscreen.jsx", RUNNER / "src/utils/createMenu.js"]
    if not main.exists() or any(path.stat().st_mtime > main.stat().st_mtime for path in sources):
        subprocess.run([npm, "exec", "--", "electron-forge", "package"], cwd=RUNNER, check=True)
    if not main.exists() or any(path.stat().st_mtime > main.stat().st_mtime for path in sources):
        raise SystemExit("Dandori no generó el paquete de aplicación.")
    (BUNDLE / "package.json").write_text(json.dumps({"name": "p4ap-dandori", "main": "main/index.js"}),
                                          encoding="utf-8")
    return RUNNER / "node_modules/electron/dist/electron.exe"


def write_status(path, phase, message=""):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps({"phase": phase, "message": message}, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)


def generate_maps(source, preset_path, status):
    """Run the map generator on a private copy of extracted JSON files."""
    status = status.resolve()
    status.parent.mkdir(parents=True, exist_ok=True)
    try:
        source = source.resolve()
        for folder in ("Maps/Main/Area", "Core", "Placeables"):
            if not (source / folder).is_dir():
                raise ValueError(f"Falta {folder} en la carpeta de archivos extraídos.")
        runs = (ROOT / "build/map-runs").resolve()
        if runs.is_relative_to(source) or source == runs:
            raise ValueError("La carpeta de origen contiene la carpeta de salida.")
        for directory, dirs, files in os.walk(source):
            for name in dirs + files:
                path = Path(directory) / name
                if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
                    raise ValueError("La carpeta de origen contiene enlaces. Usa una copia normal de los archivos.")
        preset = runner_settings(prepare_settings(validate(json.loads(preset_path.read_text(encoding="utf-8"))), DEFAULTS))
        npm = prepare()
        electron = build_bundle(npm)
        run = runs / uuid4().hex
        run.mkdir(parents=True)
        game = run / "Carrot4"
        write_status(status, "copying", str(game))
        shutil.copytree(source, game)
        defaults = {
            "weights": {}, "creaturesLfL": True, "treasuresLfL": True, "randPileAmounts": False,
            "retainMaterials": True, "sproutMultiplier": [100, 100], "creatureWeightMultiplier": [100, 100],
            "purpleDirectHitMultiplier": [100, 100], "poisonDamageMultiplier": [100, 100],
            "healthMultiplier": [100, 100], "freezeMultiplier": [100, 100], "shopMultiplier": [100, 100],
            "shopUnlockMultiplier": [100, 100], "treasureWeightMultiplier": [100, 100],
            "creatureSparkliumMultiplier": [100, 100], "freezeDamageMultiplier": [100, 100],
        }
        result = run / "result.json"
        job = run / "job.json"
        job.write_text(json.dumps({"gameDir": str(game), "preset": defaults | preset, "result": str(result)}),
                       encoding="utf-8")
        write_status(status, "generating", str(game))
        env = {**os.environ, "P4AP_BATCH_JOB": str(job), "P4AP_DANDORI_USER_DATA": str(USER_DATA)}
        env.pop("P4AP_DANDORI_SMOKE", None)
        env.pop("P4AP_DANDORI_PRESET", None)
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        completed = subprocess.run([str(electron), str(BUNDLE)], cwd=RUNNER, env=env, creationflags=flags)
        outcome = json.loads(result.read_text(encoding="utf-8")) if result.exists() else {}
        if completed.returncode or not outcome.get("ok"):
            raise RuntimeError(outcome.get("message", "El generador terminó sin resultado."))
        write_status(status, "done", str(game))
    except Exception as exc:
        write_status(status, "failed", str(exc))
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--launch", type=Path, help="Launch Dandori with this preset")
    parser.add_argument("--smoke", type=Path, help="Test the bundled preset loader without opening a window")
    parser.add_argument("--batch-source", type=Path, help="Generate maps in a copy of this extracted game folder")
    parser.add_argument("--preset", type=Path)
    parser.add_argument("--status", type=Path)
    args = parser.parse_args()
    if args.batch_source:
        if not args.preset or not args.status:
            parser.error("--batch-source requires --preset and --status")
        generate_maps(args.batch_source, args.preset, args.status)
        return
    preset = None
    if args.launch:
        preset = args.launch.resolve()
        values = runner_settings(prepare_settings(validate(json.loads(preset.read_text(encoding="utf-8"))), DEFAULTS))
    npm = prepare()
    if preset or args.smoke:
        electron = build_bundle(npm)
        if args.smoke:
            values = runner_settings(prepare_settings(DEFAULTS, DEFAULTS))
        with TemporaryDirectory(dir=ROOT / "build") as folder:
            active = Path(folder) / "preset.json"
            active.write_text(json.dumps(values), encoding="utf-8")
            env = {**os.environ, "P4AP_DANDORI_PRESET": str(active), "P4AP_DANDORI_USER_DATA": str(USER_DATA)}
            if args.smoke:
                env["P4AP_DANDORI_SMOKE"] = str(args.smoke.resolve())
            subprocess.run([str(electron), str(BUNDLE)], cwd=RUNNER, env=env, check=True)
    else:
        print(f"Dandori preparado en {RUNNER}")


if __name__ == "__main__":
    main()
