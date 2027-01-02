"""Desktop launcher and read-only Archipelago tracker for Pikmin 4."""
import json
import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import urllib.error
import urllib.request
import webbrowser
import zipfile

from tools.dandori_preset import yaml_options
from tools.i18n import CATEGORY_LABELS, resolve_lang, tr
from tools.launch import seed_signature
from tools.map_icons import MapIconLibrary
from tools.radar_maps import RadarMapProvider, extract_scene_code
from tools.tracker_logic import (
    KEY_ITEM_BADGES,
    badge_label,
    describe_location_notes,
    evaluate_location,
    field_cap_from_counts,
    format_map_label,
    inventory_counts,
    match_map_for_level,
    oatchi_tier,
    parse_current_level,
    parse_player_pos,
    tracker_stats,
)
from tools.unified_randomizer import RandomizerEditor

ROOT = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1]
RESOURCES = Path(getattr(sys, "_MEIPASS", ROOT))
CONFIG = ROOT / "config.local.json"

# Botanical dark palette
BG_SIDE = "#0e141b"
BG_MAIN = "#131b24"
BG_CARD = "#1a2532"
BG_INPUT = "#151f2b"
BG_BORDER = "#243447"
BG_HOVER = "#233345"
BG_ACTIVE = "#1f3229"
ACCENT = "#a7e05a"
ACCENT_HOVER = "#bcf075"
ACCENT_DARK = "#122014"
TEAL = "#5ec4b6"
FG = "#edf3f8"
FG_MUTED = "#8ea2b8"
FG_DIM = "#647a91"
OK = "#6fe08b"
WARN = "#f2c14e"
ERR = "#f06c75"

CANONICAL_CATEGORIES = ("Tesoros", "Criaturas", "Objetos", "Rutas y entorno", "Historia", "General")


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return {}


def read_appikmin4_meta(path):
    """Extract room metadata (server, slot_name, seed) from a .appikmin4 file."""
    path = Path(path)
    data = {}
    manifest = {}
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path, "r") as zf:
            names = set(zf.namelist())
            if "patch.json" in names:
                data = json.loads(zf.read("patch.json").decode("utf-8"))
            if "archipelago.json" in names:
                manifest = json.loads(zf.read("archipelago.json").decode("utf-8"))
    else:
        data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        data = {}
    if not isinstance(manifest, dict):
        manifest = {}
    return {
        "server": str(data.get("server") or manifest.get("server") or "").strip(),
        "slot_name": str(data.get("slot_name") or manifest.get("player_name") or "").strip(),
        "seed": str(data.get("seed") or "").strip(),
    }


def read_appikmin4_version(path):
    """Extract world_version string from a .appikmin4 file (empty if missing)."""
    path = Path(path)
    data = {}
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path, "r") as zf:
            if "patch.json" in zf.namelist():
                data = json.loads(zf.read("patch.json").decode("utf-8"))
    else:
        data = json.loads(path.read_text(encoding="utf-8"))
    return str(data.get("world_version") or "").strip() if isinstance(data, dict) else ""


def _parse_semver(text):
    parts = str(text or "").strip().split(".")
    if len(parts) < 2 or not all(p.isdigit() for p in parts[:3]):
        return None
    nums = tuple(int(p) for p in parts[:3])
    return nums + (0,) * (3 - len(nums))


def open_path(path):
    """Open a folder in the OS file manager (Windows, Linux, macOS)."""
    target = str(path)
    if os.name == "nt":
        os.startfile(target)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", target])
    else:
        subprocess.Popen(["xdg-open", target])


def defaults():
    if os.name == "nt":
        install = Path(r"C:\Recomp Library\pluckomp")
        roots = sorted(Path(tempfile.gettempdir()).glob("archipelago-pikmin4-*"),
                       key=lambda p: p.stat().st_mtime, reverse=True)
        ap = next((p for p in roots if (p / "CommonClient.py").is_file()), Path(""))
        python = ap / ".venv313/Scripts/python.exe"
        extract = install / "work/extract/0100B7C00933A800/v393216"
        if not (extract / "exefs").is_dir():
            extract = install / "work/extract/0100B7C00933A800/v327680"
        game_name = "pluckomp-ap.exe"
    else:
        install = Path.home() / "pluckomp"
        ap = Path("")
        python = ap / ".venv/bin/python"
        extract = install / "work/extract/0100B7C00933A800/v393216"
        if not (extract / "exefs").is_dir():
            extract = install / "work/extract/0100B7C00933A800/v327680"
        game_name = "pluckomp-ap"
    return {"ap_root": str(ap) if ap != Path("") else "",
            "python": str(python) if python.is_file() else (shutil.which("python3") or shutil.which("python") or ""),
            "game": str(ROOT / "build/pluckomp-ap-test" / game_name),
            "exefs": str(extract / "exefs"), "romfs": str(extract / "romfs"),
            "name": "PikminTester", "server": "archipelago.gg:38281", "area_scope": "first_three",
            "goal": "treasure_hunt", "treasure_goal_percentage": 50, "area_goal_percentage": 100, "creature_activity": "normal",
            "pass_placement": "anywhere", "key_placement": "anywhere",
            "story_placement": "anywhere", "token_placement": "anywhere",
            "randomizer": "multiworld", "area_unlocks": "individual",
            "area_sparklium_requirement": "vanilla", "area_order": "vanilla",
            "include_caves": True, "individual_cave_keys": True, "dandori_cave_keys": "off", "story_logic": True,
            "story_components": True, "randomize_onions": "all_except_red", "onion_logic": True, "randomize_red_onion": False, "flarlic_logic": True,
            "rescue_logic": True, "oatchi_logic": True, "include_night": True, "surface_treasures": True,
            "include_olimar": False, "include_command_post": False, "creaturesanity": False,
            "exploration_checks": False, "wild_pikmin_checks": False, "encounter_checks": False, "breakable_checks": False,
            "mechanism_checks": False, "discovery_checks": False, "sparklium_checks": "off", "dandori_preset": True,
            "button_style": "nintendo", "language": "auto",
            "qol_fast_seeds": "10x", "qol_oatchi_carry_speed": "2x",
            "qol_skip_tutorials": True,
            "qol_skip_cutscenes": True, "qol_skip_chatter": True,
            "qol_skip_first_day": True, "qol_no_creature_sparklium": True}


class Launcher:
    def __init__(self, root):
        self.root = root
        saved = read_json(CONFIG)
        self.config = defaults() | saved
        self.lang = resolve_lang(self.config.get("language", "auto"))
        if not saved.get("story_components", False) and "story_logic" in saved:
            for key in ("onion_logic", "flarlic_logic", "rescue_logic", "oatchi_logic", "include_night", "surface_treasures"):
                self.config[key] = saved["story_logic"]
        if "randomize_onions" not in saved:
            if saved.get("randomize_red_onion"):
                self.config["randomize_onions"] = "all"
            elif saved.get("onion_logic") is False:
                self.config["randomize_onions"] = "local"
            else:
                self.config["randomize_onions"] = "all_except_red"
        for key in ("pass_placement", "key_placement", "story_placement", "token_placement"):
            if key not in saved or saved[key] == "inherit":
                legacy_local = saved.get("randomizer") == "local_progression" and key != "token_placement"
                self.config[key] = "local" if legacy_local else "anywhere"
        if self.config.get("server") == "local":
            self.config["server"] = "archipelago.gg:38281"

        self.values = {}
        self.process = None
        self.runtime = None
        self.events = queue.Queue()
        self.tracker_data = {}
        self.marker_coords = self._load_marker_coords(self.lang)
        self.radar_maps = RadarMapProvider(ROOT / "build" / "tracker-maps")
        self.map_icons = MapIconLibrary(
            self.radar_maps,
            ROOT / "build" / "tracker-maps",
            RESOURCES / "worlds" / "pikmin4" / "real_treasures.json",
        )
        self._radar_photo = None
        self._radar_photo_key = None
        self.map_view = {"scale": 1.0, "offset_x": 0.0, "offset_y": 0.0, "drag": None, "auto": True}
        self._map_points = []
        self._map_landmarks = []
        self._map_selected_id = None
        self._map_hover_id = None
        self._map_hover_lm = None
        self._map_hover_xy = (0, 0)
        self._hover_thumb = None
        self._map_visible = []
        self._last_level_sig = None
        self._last_followed_level = ""
        self._player_pos = None
        self._last_pos_sig = None
        self.password = tk.StringVar()
        self.last_rows = None
        self.last_patch_info = tk.StringVar(
            value=self.config.get("last_patch_summary") or tr("no_patch_loaded", self.lang)
        )
        self.status = tk.StringVar(value=tr("status_idle", self.lang))
        self.paths_health = tk.StringVar(value="")
        self.path_badges = {}

        root.title("Pikmin 4 · Archipelago")
        root.geometry("1180x760")
        root.minsize(920, 620)
        root.configure(bg=BG_MAIN)
        icon = RESOURCES / "assets/launcher.ico"
        icon_png = RESOURCES / "assets/launcher-mark.png"
        if os.name == "nt" and icon.is_file():
            root.iconbitmap(str(icon))
        elif icon_png.is_file():
            try:
                self._win_icon = tk.PhotoImage(file=str(icon_png))
                root.iconphoto(True, self._win_icon)
            except tk.TclError:
                pass
        root.protocol("WM_DELETE_WINDOW", self.close)

        self._configure_styles(root)

        shell = tk.Frame(root, bg=BG_MAIN)
        shell.pack(fill="both", expand=True)

        # Left navigation rail
        self._build_sidebar(shell)

        # Right main area
        main = tk.Frame(shell, bg=BG_MAIN)
        main.pack(side="left", fill="both", expand=True)

        # Compact header bar (replaces the tall 112px hero banner)
        header = tk.Frame(main, bg=BG_MAIN, padx=24, pady=14)
        header.pack(fill="x")
        title_box = tk.Frame(header, bg=BG_MAIN)
        title_box.pack(side="left", fill="x", expand=True)
        self.page_meta = (
            (tr("nav_play", self.lang), tr("sub_play", self.lang)),
            (tr("nav_options", self.lang), tr("sub_options", self.lang)),
            (tr("nav_tracker", self.lang), tr("sub_tracker", self.lang)),
            (tr("nav_games", self.lang), tr("sub_games", self.lang)),
            (tr("nav_settings", self.lang), tr("sub_settings", self.lang)),
            (tr("nav_log", self.lang), tr("sub_log", self.lang)),
        )
        self.page_title = tk.Label(title_box, text=self.page_meta[0][0], bg=BG_MAIN, fg=FG,
                                   font=("Segoe UI", 18, "bold"))
        self.page_title.pack(anchor="w")
        self.page_subtitle = tk.Label(title_box, text=self.page_meta[0][1], bg=BG_MAIN, fg=FG_MUTED,
                                      font=("Segoe UI", 9))
        self.page_subtitle.pack(anchor="w", pady=(1, 0))

        # Global quick action cluster in header
        actions = tk.Frame(header, bg=BG_MAIN)
        actions.pack(side="right")
        self.stop_button = ttk.Button(actions, text=tr("stop_session", self.lang), command=self.stop, state="disabled")
        self.stop_button.pack(side="right", padx=(6, 0))
        self.start_button = ttk.Button(actions, text=tr("start_session", self.lang), style="Primary.TButton",
                                       command=lambda: self.start(False))
        self.start_button.pack(side="right")

        # Subtle hairline divider
        tk.Frame(main, bg=BG_BORDER, height=1).pack(fill="x", padx=24)

        # Compact update / outdated-recomp notice bar (hidden when everything is up to date)
        self._notice_bar = tk.Frame(main, bg=BG_MAIN, padx=24)
        self._recomp_banner = tk.Label(
            self._notice_bar, text="", bg="#2b2517", fg=WARN,
            font=("Segoe UI", 9, "bold"), anchor="w", padx=12, pady=6, cursor="hand2",
            highlightbackground="#5e4c21", highlightthickness=1,
        )
        self._recomp_banner.bind("<Button-1>", lambda _e: self.tabs.select(4))
        self._launcher_banner = tk.Label(
            self._notice_bar, text="", bg=BG_ACTIVE, fg=ACCENT,
            font=("Segoe UI", 9, "bold"), anchor="w", padx=12, pady=6, cursor="hand2",
            highlightbackground=ACCENT, highlightthickness=1,
        )
        self._update_url = ""
        self._recomp_shown = False
        self._launcher_shown = False
        self._notice_packed = False
        self._launcher_banner.bind("<Button-1>", lambda _e: webbrowser.open(self._update_url) if self._update_url else None)

        # Content pages
        self.tabs = ttk.Notebook(main, style="Hidden.TNotebook")
        self.tabs.pack(fill="both", expand=True, padx=24, pady=(14, 16))

        self.paths = ttk.Frame(self.tabs, style="Main.TFrame")
        self.options = ttk.Frame(self.tabs, style="Main.TFrame")
        self.tracker = ttk.Frame(self.tabs, style="Main.TFrame")
        self.games = ttk.Frame(self.tabs, style="Main.TFrame")
        self.settings = ttk.Frame(self.tabs, style="Main.TFrame")
        self.logs = ttk.Frame(self.tabs, style="Main.TFrame")

        for frame, title in (
            (self.paths, tr("nav_play", self.lang)),
            (self.options, tr("nav_options", self.lang)),
            (self.tracker, tr("nav_tracker", self.lang)),
            (self.games, tr("nav_games", self.lang)),
            (self.settings, tr("nav_settings", self.lang)),
            (self.logs, tr("nav_log", self.lang)),
        ):
            self.tabs.add(frame, text=title)
        self.tabs.bind("<<NotebookTabChanged>>", self.change_page)

        self.build_paths()
        self.build_options()
        self.build_tracker()
        self.build_games()
        self.build_settings()
        self.build_logs()

        self.update_path_health()
        self._pending_launcher_update = None
        self._refresh_recomp_notice()
        self._start_launcher_update_check()
        self.change_page()
        root.after(300, self.poll)

    def _refresh_recomp_notice(self):
        game_raw = str(self.variable("game").get() if "game" in self.values else self.config.get("game", "")).strip()
        show_recomp = False
        if game_raw and Path(game_raw).is_file():
            try:
                from tools.build_pluckomp_ap import is_recomp_outdated
                outdated, reason = is_recomp_outdated(Path(game_raw), RESOURCES / "native")
            except Exception:
                outdated, reason = False, "ok"
            if outdated and reason in ("missing_stamp", "hash_mismatch"):
                show_recomp = True
                if self.lang == "es":
                    msg = ("⚠ Tu pluckomp-ap.exe está desactualizado (o es anterior al detector). "
                           "Haz clic aquí para ir a Ajustes y pulsar Prepare Pluckomp AP.")
                else:
                    msg = ("⚠ Your pluckomp-ap.exe is outdated (or predates update checks). "
                           "Click here to open Settings and run Prepare Pluckomp AP.")
                self._recomp_banner.configure(text=msg)
        if show_recomp:
            if not self._recomp_shown:
                self._recomp_banner.pack(fill="x", pady=(8, 0))
                self._recomp_shown = True
        else:
            if self._recomp_shown:
                self._recomp_banner.pack_forget()
                self._recomp_shown = False
        self._sync_notice_bar()

    def _sync_notice_bar(self):
        any_shown = self._recomp_shown or self._launcher_shown
        if any_shown:
            if not self._notice_packed:
                self._notice_bar.pack(fill="x", before=self.tabs)
                self._notice_packed = True
        else:
            if self._notice_packed:
                self._notice_bar.pack_forget()
                self._notice_packed = False

    def _apply_launcher_update_banner(self, info):
        if not info:
            return
        try:
            if not self._launcher_banner.winfo_exists():
                return
        except tk.TclError:
            return
        self._update_url = info["url"]
        tag = info["tag"]
        if self.lang == "es":
            msg = f"⬆ Nueva versión del launcher disponible: {tag} (haz clic para abrir GitHub)"
        else:
            msg = f"⬆ New launcher update available: {tag} (click to open GitHub)"
        self._launcher_banner.configure(text=msg)
        if not self._launcher_shown:
            self._launcher_banner.pack(fill="x", pady=(8, 0))
            self._launcher_shown = True
        self._sync_notice_bar()

    def _start_launcher_update_check(self):
        def worker():
            try:
                from tools.update_check import LAUNCHER_VERSION, check_launcher_update
                info = check_launcher_update(LAUNCHER_VERSION, timeout=4.0)
            except Exception:
                info = None
            if info:
                # Hand off to the main thread via poll() (calling root.after from a thread is unsafe in Tk).
                self._pending_launcher_update = info

        threading.Thread(target=worker, daemon=True).start()

    def _configure_styles(self, root):
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", background=BG_MAIN, foreground=FG, fieldbackground=BG_INPUT,
                        bordercolor=BG_BORDER, lightcolor=BG_MAIN, darkcolor=BG_MAIN,
                        troughcolor=BG_INPUT, focuscolor=BG_MAIN, font=("Segoe UI", 10))
        style.configure("Main.TFrame", background=BG_MAIN)
        style.configure("Card.TFrame", background=BG_CARD)
        style.configure("CardTitle.TLabel", background=BG_CARD, foreground=FG_MUTED,
                        font=("Segoe UI", 8, "bold"))
        style.configure("CardHeading.TLabel", background=BG_CARD, foreground=FG,
                        font=("Segoe UI", 12, "bold"))
        style.configure("CardText.TLabel", background=BG_CARD, foreground=FG, font=("Segoe UI", 10))
        style.configure("CardMuted.TLabel", background=BG_CARD, foreground=FG_MUTED, font=("Segoe UI", 9))
        style.configure("CardValue.TLabel", background=BG_CARD, foreground=ACCENT,
                        font=("Segoe UI", 18, "bold"))
        style.configure("Muted.TLabel", background=BG_MAIN, foreground=FG_MUTED, font=("Segoe UI", 9))
        style.configure("TEntry", fieldbackground=BG_INPUT, foreground=FG, bordercolor=BG_BORDER,
                        lightcolor=BG_INPUT, darkcolor=BG_INPUT, insertcolor=FG, padding=(10, 7))
        style.map("TEntry", bordercolor=[("focus", TEAL)])
        style.configure("TCombobox", fieldbackground=BG_INPUT, background=BG_CARD, foreground=FG,
                        arrowcolor=FG_MUTED, bordercolor=BG_BORDER, lightcolor=BG_CARD,
                        darkcolor=BG_CARD, padding=(8, 6))
        style.map("TCombobox", fieldbackground=[("readonly", BG_INPUT)],
                  foreground=[("readonly", FG)], bordercolor=[("focus", TEAL)],
                  arrowcolor=[("active", FG)])
        style.configure("TButton", background=BG_CARD, foreground=FG, relief="flat",
                        borderwidth=1, bordercolor=BG_BORDER, lightcolor=BG_CARD, darkcolor=BG_CARD,
                        focuscolor=BG_CARD, padding=(12, 7), font=("Segoe UI", 9, "bold"))
        style.map("TButton", background=[("disabled", "#17202b"), ("active", BG_HOVER)],
                  foreground=[("disabled", FG_DIM), ("active", FG)],
                  bordercolor=[("active", "#334860"), ("disabled", "#1d2836")])
        style.configure("Primary.TButton", background=ACCENT, foreground=ACCENT_DARK,
                        relief="flat", borderwidth=0, bordercolor=ACCENT, lightcolor=ACCENT,
                        darkcolor=ACCENT, focuscolor=ACCENT, font=("Segoe UI", 10, "bold"), padding=(16, 8))
        style.map("Primary.TButton", background=[("active", ACCENT_HOVER), ("disabled", "#2e3d28")],
                  foreground=[("disabled", "#7c9473")])
        style.configure("Secondary.TButton", background="#1f3142", foreground=TEAL,
                        relief="flat", borderwidth=1, bordercolor="#2d495a", lightcolor="#1f3142",
                        darkcolor="#1f3142", focuscolor="#1f3142", padding=(14, 8),
                        font=("Segoe UI", 9, "bold"))
        style.map("Secondary.TButton", background=[("active", "#284156"), ("disabled", "#17202b")])
        style.configure("Danger.TButton", background="#2d1d24", foreground=ERR,
                        relief="flat", borderwidth=1, bordercolor="#4a2a33", lightcolor="#2d1d24",
                        darkcolor="#2d1d24", focuscolor="#2d1d24", padding=(12, 7),
                        font=("Segoe UI", 9, "bold"))
        style.map("Danger.TButton", background=[("active", "#3e242f"), ("disabled", "#1c181d")])
        style.configure("TCheckbutton", background=BG_MAIN, foreground=FG,
                        indicatorbackground=BG_INPUT, indicatorforeground=ACCENT_DARK,
                        upperbordercolor=BG_BORDER, lowerbordercolor=BG_BORDER,
                        focuscolor=BG_MAIN, padding=(4, 4))
        style.map("TCheckbutton",
                  background=[("disabled", BG_MAIN), ("pressed", BG_MAIN), ("active", BG_MAIN)],
                  foreground=[("disabled", FG_DIM), ("active", FG)],
                  indicatorbackground=[("disabled", "#1b2430"), ("selected", ACCENT), ("active", BG_HOVER)],
                  indicatorforeground=[("disabled", "#556475"), ("selected", ACCENT_DARK)])
        style.configure("Vertical.TScrollbar", background="#2a3a4d", troughcolor="#111821",
                        bordercolor="#111821", lightcolor="#2a3a4d", darkcolor="#2a3a4d",
                        arrowcolor=FG_MUTED, gripcount=0, borderwidth=0, width=11)
        style.map("Vertical.TScrollbar", background=[("active", "#3b5069"), ("pressed", "#47607d")])
        style.configure("Horizontal.TScrollbar", background="#2a3a4d", troughcolor="#111821",
                        bordercolor="#111821", lightcolor="#2a3a4d", darkcolor="#2a3a4d",
                        arrowcolor=FG_MUTED, gripcount=0, borderwidth=0, width=11)
        style.configure("TNotebook", background=BG_MAIN, borderwidth=0,
                        bordercolor=BG_MAIN, lightcolor=BG_MAIN, darkcolor=BG_MAIN)
        style.configure("TNotebook.Tab", background=BG_CARD, foreground=FG_MUTED,
                        borderwidth=0, bordercolor=BG_MAIN, lightcolor=BG_CARD,
                        darkcolor=BG_CARD, focuscolor=BG_CARD, padding=(14, 7))
        style.map("TNotebook.Tab",
                  background=[("selected", BG_ACTIVE), ("active", BG_HOVER)],
                  foreground=[("selected", ACCENT), ("active", FG)])
        root.option_add("*TCombobox*Listbox.background", BG_INPUT)
        root.option_add("*TCombobox*Listbox.foreground", FG)
        root.option_add("*TCombobox*Listbox.selectBackground", "#2d4c45")
        root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        style.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor=BG_INPUT,
                        bordercolor=BG_INPUT, lightcolor=ACCENT, darkcolor=ACCENT,
                        borderwidth=0, thickness=8)
        style.configure("Treeview", background=BG_CARD, fieldbackground=BG_CARD,
                        foreground=FG, bordercolor=BG_CARD, lightcolor=BG_CARD, darkcolor=BG_CARD,
                        rowheight=30, borderwidth=0)
        style.configure("Treeview.Heading", background="#213040", foreground=FG_MUTED,
                        bordercolor="#213040", lightcolor="#213040", darkcolor="#213040",
                        font=("Segoe UI", 9, "bold"), padding=(8, 7), borderwidth=0)
        style.map("Treeview", background=[("selected", "#27443d")],
                  foreground=[("selected", "#ffffff")])
        style.layout("Hidden.TNotebook.Tab", [])
        style.configure("Hidden.TNotebook", background=BG_MAIN, borderwidth=0,
                        bordercolor=BG_MAIN, lightcolor=BG_MAIN, darkcolor=BG_MAIN)

    def _build_sidebar(self, shell):
        sidebar = tk.Frame(shell, bg=BG_SIDE, width=212)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        brand = tk.Frame(sidebar, bg=BG_SIDE, padx=18, pady=20)
        brand.pack(fill="x")
        self.logo = None
        logo_path = RESOURCES / "assets/launcher-mark.png"
        if logo_path.is_file():
            self.logo = tk.PhotoImage(file=str(logo_path))
            tk.Label(brand, image=self.logo, bg=BG_SIDE).pack(side="left", padx=(0, 10))
        brand_text = tk.Frame(brand, bg=BG_SIDE)
        brand_text.pack(side="left")
        tk.Label(brand_text, text="Pikmin 4", bg=BG_SIDE, fg=FG,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(brand_text, text="ARCHIPELAGO", bg=BG_SIDE, fg=ACCENT,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")

        tk.Frame(sidebar, bg=BG_BORDER, height=1).pack(fill="x", padx=16, pady=(0, 12))

        nav_items = (
            ("▶", tr("nav_play", self.lang)),
            ("◈", tr("nav_options", self.lang)),
            ("◎", tr("nav_tracker", self.lang)),
            ("▤", tr("nav_games", self.lang)),
            ("⚙", tr("nav_settings", self.lang)),
            ("≡", tr("nav_log", self.lang)),
        )
        self.nav_rows = []
        for index, (glyph, title) in enumerate(nav_items):
            row = tk.Frame(sidebar, bg=BG_SIDE, cursor="hand2")
            row.pack(fill="x", padx=10, pady=2)
            bar = tk.Frame(row, bg=BG_SIDE, width=3)
            bar.pack(side="left", fill="y")
            icon_lbl = tk.Label(row, text=glyph, bg=BG_SIDE, fg=FG_MUTED,
                                font=("Segoe UI", 10), width=3)
            icon_lbl.pack(side="left", pady=9)
            text_lbl = tk.Label(row, text=title, bg=BG_SIDE, fg=FG_MUTED,
                                font=("Segoe UI", 10), anchor="w")
            text_lbl.pack(side="left", fill="x", expand=True, pady=9)
            for widget in (row, icon_lbl, text_lbl):
                widget.bind("<Button-1>", lambda _, i=index: self.tabs.select(i))
            self.nav_rows.append((row, bar, icon_lbl, text_lbl))

        # Status card pinned at the bottom of the sidebar
        status_card = tk.Frame(sidebar, bg=BG_CARD, padx=12, pady=10,
                               highlightbackground=BG_BORDER, highlightthickness=1)
        status_card.pack(side="bottom", fill="x", padx=12, pady=14)
        status_head = tk.Frame(status_card, bg=BG_CARD)
        status_head.pack(fill="x")
        self.status_dot = tk.Label(status_head, text="●", bg=BG_CARD, fg=FG_DIM,
                                   font=("Segoe UI", 9))
        self.status_dot.pack(side="left", padx=(0, 6))
        tk.Label(status_head, text=tr("status_heading", self.lang), bg=BG_CARD, fg=FG_MUTED,
                 font=("Segoe UI", 7, "bold")).pack(side="left")
        tk.Label(status_card, textvariable=self.status, bg=BG_CARD, fg=FG,
                 font=("Segoe UI", 9), wraplength=160, justify="left").pack(anchor="w", pady=(4, 0))

        # Right border separating sidebar from content
        tk.Frame(shell, bg=BG_BORDER, width=1).pack(side="left", fill="y")

    def _card(self, parent, padding=(18, 16)):
        outer = tk.Frame(parent, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1)
        inner = tk.Frame(outer, bg=BG_CARD, padx=padding[0], pady=padding[1])
        inner.pack(fill="both", expand=True)
        return outer, inner

    def _set_status(self, text, color=None):
        self.status.set(text)
        if not hasattr(self, "status_dot"):
            return
        if color is None:
            low = text.casefold()
            if "error" in low or "desconectado" in low or "disconnected" in low or "failed" in low:
                color = ERR
            elif "juego iniciado" in low or "game running" in low or "listo" in low or "ready" in low or "guardada" in low or "saved" in low:
                color = OK
            elif any(w in low for w in ("preparando", "preparing", "conectando", "connecting", "construyendo", "building", "cerrando", "closing", "downloading", "descargando")):
                color = WARN
            else:
                color = FG_DIM
        self.status_dot.configure(fg=color)

    def change_page(self, *_):
        if not hasattr(self, "nav_rows"):
            return
        selected = self.tabs.index(self.tabs.select()) if self.tabs.select() else 0
        title, subtitle = self.page_meta[selected]
        self.page_title.configure(text=title)
        self.page_subtitle.configure(text=subtitle)
        for index, (row, bar, icon_lbl, text_lbl) in enumerate(self.nav_rows):
            active = index == selected
            bg = BG_ACTIVE if active else BG_SIDE
            fg = ACCENT if active else FG_MUTED
            row.configure(bg=bg)
            bar.configure(bg=ACCENT if active else BG_SIDE)
            icon_lbl.configure(bg=bg, fg=fg)
            text_lbl.configure(bg=bg, fg=FG if active else FG_MUTED,
                               font=("Segoe UI", 10, "bold" if active else "normal"))

    def variable(self, key, boolean=False):
        if key not in self.values:
            cls = tk.BooleanVar if boolean else tk.StringVar
            self.values[key] = cls(value=self.config.get(key, False if boolean else ""))
        return self.values[key]

    # ───────────────────────── Page 0: Play ─────────────────────────
    def build_paths(self):
        # Card 1: .appikmin4 quick loader
        patch_outer, patch_inner = self._card(self.paths)
        patch_outer.pack(fill="x", pady=(0, 14))
        top_row = tk.Frame(patch_inner, bg=BG_CARD)
        top_row.pack(fill="x")
        info_col = tk.Frame(top_row, bg=BG_CARD)
        info_col.pack(side="left", fill="x", expand=True)
        tk.Label(info_col, text=tr("patch_card_eyebrow", self.lang), bg=BG_CARD, fg=TEAL,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(info_col, text=tr("patch_card_title", self.lang),
                 bg=BG_CARD, fg=FG, font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(2, 3))
        tk.Label(info_col, textvariable=self.last_patch_info, bg=BG_CARD, fg=FG_MUTED,
                 font=("Segoe UI", 9), wraplength=540, justify="left").pack(anchor="w")
        ttk.Button(top_row, text=tr("open_appikmin4", self.lang), style="Secondary.TButton",
                   command=self.open_appikmin4).pack(side="right", padx=(14, 0), pady=4)

        # Card 2: Connection details
        conn_outer, conn_inner = self._card(self.paths)
        conn_outer.pack(fill="x", pady=(0, 14))
        conn_head = tk.Frame(conn_inner, bg=BG_CARD)
        conn_head.pack(fill="x", pady=(0, 12))
        tk.Label(conn_head, text=tr("conn_title", self.lang), bg=BG_CARD, fg=FG,
                 font=("Segoe UI", 12, "bold")).pack(side="left")
        self.health_label = tk.Label(conn_head, textvariable=self.paths_health, bg=BG_CARD,
                                     fg=OK, font=("Segoe UI", 9, "bold"), cursor="hand2")
        self.health_label.pack(side="right")
        self.health_label.bind("<Button-1>", lambda _: self.tabs.select(4))

        grid = tk.Frame(conn_inner, bg=BG_CARD)
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=2)
        grid.columnconfigure(1, weight=1)
        grid.columnconfigure(2, weight=1)

        tk.Label(grid, text=tr("lbl_server", self.lang), bg=BG_CARD, fg=FG_MUTED,
                 font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 4))
        tk.Label(grid, text=tr("lbl_slot", self.lang), bg=BG_CARD, fg=FG_MUTED,
                 font=("Segoe UI", 8, "bold")).grid(row=0, column=1, sticky="w", padx=(12, 0), pady=(0, 4))
        tk.Label(grid, text=tr("lbl_password", self.lang), bg=BG_CARD, fg=FG_MUTED,
                 font=("Segoe UI", 8, "bold")).grid(row=0, column=2, sticky="w", padx=(12, 0), pady=(0, 4))

        ttk.Entry(grid, textvariable=self.variable("server")).grid(row=1, column=0, sticky="ew")
        ttk.Entry(grid, textvariable=self.variable("name")).grid(row=1, column=1, sticky="ew", padx=(12, 0))
        ttk.Entry(grid, textvariable=self.password, show="•").grid(row=1, column=2, sticky="ew", padx=(12, 0))

        action_bar = tk.Frame(conn_inner, bg=BG_CARD)
        action_bar.pack(fill="x", pady=(14, 0))
        ttk.Button(action_bar, text=tr("save_connection", self.lang), command=self.save).pack(side="left")
        self.new_button = ttk.Button(action_bar, text=tr("export_yaml", self.lang), command=self.export_yaml)
        self.new_button.pack(side="left", padx=(8, 0))
        ttk.Button(action_bar, text=tr("view_games", self.lang), command=lambda: self.tabs.select(3)).pack(side="left", padx=(8, 0))
        ttk.Button(action_bar, text=tr("configure_paths", self.lang), command=lambda: self.tabs.select(4)).pack(side="right")

        # Card 3: Quick workflow guide
        guide_outer, guide_inner = self._card(self.paths, padding=(18, 14))
        guide_outer.pack(fill="x")
        tk.Label(guide_inner, text=tr("quick_flow", self.lang), bg=BG_CARD, fg=FG_MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 8))
        steps = (
            ("1", tr("step_1", self.lang)),
            ("2", tr("step_2", self.lang)),
            ("3", tr("step_3", self.lang)),
        )
        for num, desc in steps:
            row = tk.Frame(guide_inner, bg=BG_CARD)
            row.pack(fill="x", pady=3)
            tk.Label(row, text=num, bg=BG_ACTIVE, fg=ACCENT, width=3,
                     font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 10))
            tk.Label(row, text=desc, bg=BG_CARD, fg=FG_MUTED,
                     font=("Segoe UI", 9)).pack(side="left")

    # ───────────────────────── Page 1: Options ─────────────────────────
    def build_options(self):
        self.randomizer_editor = RandomizerEditor(self.options, self, ROOT)
        self.randomizer_editor.pack(fill="both", expand=True)

    # ───────────────────────── Page 2: Tracker ─────────────────────────
    def build_tracker(self):
        metrics = tk.Frame(self.tracker, bg=BG_MAIN)
        metrics.pack(fill="x", pady=(0, 10))
        self.metric_values = [tk.StringVar(value="—") for _ in range(3)]
        for index, title in enumerate((tr("metric_locations", self.lang),
                                         tr("metric_progress", self.lang),
                                         tr("metric_goal", self.lang))):
            outer, inner = self._card(metrics, padding=(16, 12))
            outer.pack(side="left", fill="x", expand=True, padx=(0, 10 if index < 2 else 0))
            tk.Label(inner, text=title, bg=BG_CARD, fg=FG_MUTED,
                     font=("Segoe UI", 8, "bold")).pack(anchor="w")
            tk.Label(inner, textvariable=self.metric_values[index], bg=BG_CARD,
                     fg=ACCENT if index < 2 else TEAL, font=("Segoe UI", 18, "bold")).pack(anchor="w", pady=(2, 0))

        self.summary = tk.StringVar(value=tr("goal_summary_empty", self.lang))
        prog_row = tk.Frame(self.tracker, bg=BG_MAIN)
        prog_row.pack(fill="x", pady=(2, 6))
        tk.Label(prog_row, textvariable=self.summary, bg=BG_MAIN, fg=FG,
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Button(prog_row, text=tr("mark_done", self.lang),
                   command=self.send_selected_location).pack(side="right")
        self.flarlic_badge_var = tk.StringVar(value=tr("flarlic_badge", self.lang, cur=0, cap=20))
        self.flarlic_badge = tk.Label(
            prog_row,
            textvariable=self.flarlic_badge_var,
            bg="#1b2633",
            fg=TEAL,
            font=("Segoe UI", 8, "bold"),
            padx=9,
            pady=3,
            highlightbackground="#263547",
            highlightthickness=1,
        )
        self.flarlic_badge.pack(side="right", padx=(0, 8))

        self._progress_pct = 0.0
        self.progress = tk.Canvas(self.tracker, height=10, bg="#192431", highlightthickness=1, highlightbackground=BG_BORDER)
        self.progress.pack(fill="x", pady=(0, 8))
        self.progress.bind("<Configure>", lambda _e: self._paint_progress_bar())

        badges_row = tk.Frame(self.tracker, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1, padx=8, pady=5)
        badges_row.pack(fill="x", pady=(0, 10))
        self.item_badges = {}
        self._badge_icons = {}
        romfs_init = str(self.config.get("romfs") or "").strip()
        onion_by_item = {
            "Red Onion": "red", "Yellow Onion": "yellow", "Blue Onion": "blue",
            "Ice Onion": "ice", "Rock Onion": "rock", "Wing Onion": "wing",
            "White Onion": "white", "Purple Onion": "purple",
        }
        for item_name, short_label, active_color in KEY_ITEM_BADGES:
            osub = onion_by_item.get(item_name)
            tk_ico = self.map_icons.onion_tk(romfs_init, osub, size=14, framed=False) if osub else None
            if tk_ico is not None:
                self._badge_icons[item_name] = tk_ico
            lbl = tk.Label(
                badges_row,
                text=badge_label(item_name, short_label, self.lang),
                image=tk_ico if tk_ico is not None else "",
                compound="left" if tk_ico is not None else "none",
                bg="#1b2633",
                fg="#5b7085",
                font=("Segoe UI", 7, "bold"),
                padx=5,
                pady=2,
                highlightbackground="#263547",
                highlightthickness=1,
            )
            lbl.pack(side="left", padx=(0, 3))
            self.item_badges[item_name] = (lbl, active_color)

        bar = tk.Frame(self.tracker, bg=BG_MAIN)
        bar.pack(fill="x", pady=(0, 10))
        self._cat_labels = CATEGORY_LABELS.get(self.lang, CATEGORY_LABELS["en"])
        self._cat_by_display = {v: k for k, v in self._cat_labels.items()}
        self._all_cats_label = tr("all_categories", self.lang)
        self._all_areas_label = tr("all_areas", self.lang)
        self._filter_labels = {
            "all": tr("filter_all", self.lang),
            "pending": tr("filter_pending", self.lang),
            "accessible": tr("filter_accessible", self.lang),
            "blocked": tr("filter_blocked", self.lang),
            "done": tr("filter_done", self.lang),
        }
        self._filter_by_display = {v: k for k, v in self._filter_labels.items()}
        self.search = tk.StringVar()
        self.filter = tk.StringVar(value=self._filter_labels["all"])
        self.area = tk.StringVar(value=self._all_areas_label)
        self.category = tk.StringVar(value=self._all_cats_label)
        ttk.Label(bar, text=tr("search", self.lang)).pack(side="left", padx=(0, 8))
        ttk.Entry(bar, textvariable=self.search).pack(side="left", fill="x", expand=True, padx=(0, 8))
        cat_values = (self._all_cats_label, *(self._cat_labels[c] for c in CANONICAL_CATEGORIES))
        ttk.Combobox(bar, textvariable=self.category, state="readonly", width=19,
                     values=cat_values).pack(side="left", padx=(0, 8))
        self.area_box = ttk.Combobox(bar, textvariable=self.area, values=(self._all_areas_label,),
                                     state="readonly", width=22)
        self.area_box.pack(side="left", padx=(0, 8))
        ttk.Combobox(bar, textvariable=self.filter,
                     values=tuple(self._filter_labels.values()),
                     state="readonly", width=13).pack(side="left")
        self.category.trace_add("write", lambda *_: self.render_tracker())
        self.search.trace_add("write", lambda *_: self.render_tracker())
        self.filter.trace_add("write", lambda *_: self.render_tracker())
        self.area.trace_add("write", lambda *_: self.render_tracker())

        pane = ttk.Panedwindow(self.tracker, orient="horizontal")
        pane.pack(fill="both", expand=True)
        left, right = tk.Frame(pane, bg=BG_MAIN), tk.Frame(pane, bg=BG_MAIN)
        pane.add(left, weight=3)
        pane.add(right, weight=1)

        self.tracker_views = ttk.Notebook(left)
        self.tracker_views.pack(fill="both", expand=True)
        list_tab = tk.Frame(self.tracker_views, bg=BG_MAIN)
        map_tab = tk.Frame(self.tracker_views, bg=BG_MAIN)
        self.tracker_views.add(list_tab, text=tr("tab_list", self.lang))
        self.tracker_views.add(map_tab, text=tr("tab_map", self.lang))
        self.tracker_views.bind("<<NotebookTabChanged>>", lambda _: self.render_map())

        table_outer = tk.Frame(list_tab, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1)
        table_outer.pack(fill="both", expand=True)
        self.locations = ttk.Treeview(table_outer, columns=("status", "category", "name"), show="headings")
        self.locations.heading("status", text=tr("col_status", self.lang))
        self.locations.heading("category", text=tr("col_category", self.lang))
        self.locations.heading("name", text=tr("col_location", self.lang))
        self.locations.column("status", width=92, stretch=False)
        self.locations.column("category", width=120, stretch=False)
        self.locations.column("name", width=400)
        self.locations.tag_configure("done", foreground="#7a8b99")
        self.locations.tag_configure("accessible", foreground="#51cf66")
        self.locations.tag_configure("blocked", foreground="#ff6b6b")
        self.locations.bind("<Double-1>", lambda _: self.jump_to_selected_on_map())
        self.locations.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(table_outer, orient="vertical", command=self.locations.yview)
        scroll.pack(side="right", fill="y")
        self.locations.configure(yscrollcommand=scroll.set)

        map_bar = tk.Frame(map_tab, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1, padx=8, pady=6)
        map_bar.pack(fill="x", pady=(0, 6))
        map_row1 = tk.Frame(map_bar, bg=BG_CARD)
        map_row1.pack(fill="x")
        tk.Label(map_row1, text=tr("map_label", self.lang), bg=BG_CARD, fg=FG_MUTED, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 6))
        default_maps = sorted({v[3] for v in self.marker_coords.values() if v[3]})
        default_pick = next((m for m in default_maps if "Area001/day" in m), default_maps[0] if default_maps else "")
        self.map_choice = tk.StringVar(value=default_pick)
        self.map_box = ttk.Combobox(map_row1, textvariable=self.map_choice, values=default_maps, state="readonly", width=34)
        self.map_box.pack(side="left", padx=(0, 10))
        self.map_choice.trace_add("write", lambda *_: self._reset_map_view())
        ttk.Button(map_row1, text=tr("map_fit", self.lang), command=self._reset_map_view).pack(side="left", padx=(0, 8))
        self.map_autofollow = tk.BooleanVar(value=True)
        ttk.Checkbutton(map_row1, text=tr("map_follow", self.lang), variable=self.map_autofollow).pack(side="left", padx=(0, 8))
        self.map_show_landmarks = tk.BooleanVar(value=True)
        lm_lbl = "Agua/Cuevas/Objetos" if self.lang == "es" else "Water/Caves/Props"
        ttk.Checkbutton(map_row1, text=lm_lbl, variable=self.map_show_landmarks, command=self.render_map).pack(side="left")
        map_row2 = tk.Frame(map_bar, bg=BG_CARD)
        map_row2.pack(fill="x", pady=(5, 0))
        self.map_count = tk.StringVar(value="0")
        tk.Label(map_row2, textvariable=self.map_count, bg=BG_CARD, fg=TEAL, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 10))
        legend_wrap = tk.Frame(map_row2, bg=BG_CARD)
        legend_wrap.pack(side="right")
        self._legend_icons = []
        es = self.lang == "es"
        for ico_tk, txt in (
            (self.map_icons.pin_tk("accessible", False, 12), "OK" if es else "Open"),
            (self.map_icons.pin_tk("blocked", False, 12), "Bloq." if es else "Locked"),
            (self.map_icons.pin_tk("done", False, 12), "Hecho" if es else "Done"),
            (self.map_icons.cave_tk("blue", "#0d141c", 14), "Cueva" if es else "Cave"),
            (self.map_icons.cave_tk("gray", "#0d141c", 14), "Reto" if es else "Challenge"),
            (self.map_icons.cave_tk("orange", "#0d141c", 14), "Batalla" if es else "Battle"),
            (self.map_icons.gate_tk("electric", 14), "Puerta" if es else "Gate"),
            (self.map_icons.prop_tk("bridge", 14), "Puente" if es else "Bridge"),
            (self.map_icons.prop_tk("pot", 14), "Jarrón" if es else "Pot"),
        ):
            if ico_tk is not None:
                self._legend_icons.append(ico_tk)
            tk.Label(
                legend_wrap,
                text=txt,
                image=ico_tk if ico_tk is not None else "",
                compound="left" if ico_tk is not None else "none",
                bg=BG_CARD,
                fg=FG_MUTED,
                font=("Segoe UI", 7),
                padx=3,
            ).pack(side="left")

        map_outer = tk.Frame(map_tab, bg=BG_INPUT, highlightbackground=BG_BORDER, highlightthickness=1)
        map_outer.pack(fill="both", expand=True)
        self.map_canvas = tk.Canvas(map_outer, bg="#0d141c", highlightthickness=0, cursor="crosshair")
        self.map_canvas.pack(fill="both", expand=True)
        self.map_status = tk.StringVar(value=tr("map_hint", self.lang))
        tk.Label(map_tab, textvariable=self.map_status, bg=BG_MAIN, fg=FG_MUTED,
                 font=("Segoe UI", 8), anchor="w").pack(fill="x", pady=(4, 0))
        self.map_canvas.bind("<Configure>", lambda _: self.render_map())
        self.map_canvas.bind("<Motion>", self._on_map_motion)
        self.map_canvas.bind("<Leave>", self._on_map_leave)
        self.map_canvas.bind("<ButtonPress-1>", self._on_map_press)
        self.map_canvas.bind("<B1-Motion>", self._on_map_drag)
        self.map_canvas.bind("<ButtonRelease-1>", self._on_map_release)
        self.map_canvas.bind("<MouseWheel>", self._on_map_zoom)

        inv_outer, inv_inner = self._card(right, padding=(12, 10))
        inv_outer.pack(fill="both", expand=True, padx=(10, 0))
        tk.Label(inv_inner, text=tr("inv_title", self.lang), bg=BG_CARD, fg=FG_MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 8))
        self.inventory = tk.Listbox(inv_inner, bg=BG_INPUT, fg=FG, selectbackground="#27443d",
                                    selectforeground="#ffffff", borderwidth=0, highlightthickness=0,
                                    font=("Segoe UI", 9))
        self.inventory.pack(fill="both", expand=True)

    # ───────────────────────── Page 3: Partidas ─────────────────────────
    def build_games(self):
        bar = tk.Frame(self.games, bg=BG_MAIN)
        bar.pack(fill="x", pady=(0, 12))
        ttk.Button(bar, text=tr("play_selected", self.lang), style="Primary.TButton",
                   command=self.play_game).pack(side="left")
        ttk.Button(bar, text=tr("open_appikmin4", self.lang), style="Secondary.TButton",
                   command=self.open_appikmin4).pack(side="left", padx=(8, 0))
        ttk.Button(bar, text=tr("refresh", self.lang), command=self.refresh_games).pack(side="left", padx=(8, 0))
        ttk.Button(bar, text=tr("delete_profile", self.lang), style="Danger.TButton",
                   command=self.delete_game).pack(side="right")

        table_outer = tk.Frame(self.games, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1)
        table_outer.pack(fill="both", expand=True)
        self.game_list = ttk.Treeview(table_outer, columns=("seed", "slot", "server"),
                                      show="headings", selectmode="browse")
        for key, label, width in (("seed", tr("col_seed", self.lang), 240),
                                  ("slot", tr("col_slot", self.lang), 180),
                                  ("server", tr("col_server", self.lang), 280)):
            self.game_list.heading(key, text=label)
            self.game_list.column(key, width=width)
        self.game_list.bind("<Double-1>", lambda _: self.play_game())
        self.game_list.pack(fill="both", expand=True)
        self.game_metadata = {}

        tk.Label(self.games, text=tr("games_tip", self.lang),
                 bg=BG_MAIN, fg=FG_MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(8, 0))
        self.refresh_games()

    # ───────────────────────── Page 4: Ajustes ─────────────────────────
    def build_settings(self):
        outer, inner = self._card(self.settings)
        outer.pack(fill="x", pady=(0, 14))
        head_row = tk.Frame(inner, bg=BG_CARD)
        head_row.pack(fill="x", pady=(0, 10))
        tk.Label(head_row, text=tr("paths_title", self.lang), bg=BG_CARD, fg=FG,
                 font=("Segoe UI", 12, "bold")).pack(side="left")
        ttk.Button(head_row, text=tr("autodetect_pluckomp", self.lang), style="Secondary.TButton",
                   command=self.autodetect_pluckomp).pack(side="right")

        grid = tk.Frame(inner, bg=BG_CARD)
        grid.pack(fill="x")
        grid.columnconfigure(2, weight=1)

        fields = (
            (tr("field_game", self.lang), "game", "file", None),
            (tr("field_exefs", self.lang), "exefs", "dir", None),
            (tr("field_romfs", self.lang), "romfs", "dir", None),
        )
        for row, (label, key, kind, marker) in enumerate(fields):
            badge = tk.Label(grid, text="●", bg=BG_CARD, fg=FG_DIM, font=("Segoe UI", 10), width=2)
            badge.grid(row=row, column=0, sticky="w", pady=6)
            self.path_badges[key] = (badge, marker)
            tk.Label(grid, text=label, bg=BG_CARD, fg=FG_MUTED, width=22, anchor="w",
                     font=("Segoe UI", 9)).grid(row=row, column=1, sticky="w", pady=6)
            var = self.variable(key)
            var.trace_add("write", lambda *_: self.update_path_health())
            ttk.Entry(grid, textvariable=var).grid(row=row, column=2, sticky="ew", pady=6, padx=(0, 8))

            def browse(v=var, mode=kind):
                value = filedialog.askdirectory() if mode == "dir" else filedialog.askopenfilename()
                if value:
                    v.set(value)

            ttk.Button(grid, text=tr("browse", self.lang), command=browse).grid(row=row, column=3, pady=6)

        ctrl_outer, ctrl_inner = self._card(self.settings)
        ctrl_outer.pack(fill="x", pady=(0, 14))
        ctrl_row = tk.Frame(ctrl_inner, bg=BG_CARD)
        ctrl_row.pack(fill="x")
        ctrl_text = tk.Frame(ctrl_row, bg=BG_CARD)
        ctrl_text.pack(side="left", fill="x", expand=True)
        tk.Label(ctrl_text, text=tr("controller_title", self.lang), bg=BG_CARD, fg=FG,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w")
        tk.Label(ctrl_text, text=tr("controller_desc", self.lang),
                 bg=BG_CARD, fg=FG_MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 0))
        button_labels = {
            "nintendo": "Nintendo (Original)",
            "ps5": "PS5 (DualSense)",
            "ps4": "PS4 (DualShock 4)",
            "xbox": "Xbox",
        }
        button_keys = {label: key for key, label in button_labels.items()}
        btn_var = self.variable("button_style")
        btn_display = tk.StringVar(value=button_labels.get(btn_var.get(), "Nintendo (Original)"))
        combo = ttk.Combobox(ctrl_row, textvariable=btn_display,
                             values=tuple(button_labels.values()), state="readonly", width=22)
        combo.pack(side="right", padx=(12, 0))
        combo.bind("<<ComboboxSelected>>", lambda _: btn_var.set(button_keys.get(btn_display.get(), "nintendo")))

        lang_row = tk.Frame(ctrl_row.master, bg=BG_CARD)
        lang_row.pack(fill="x", pady=(10, 0))
        lang_info = tk.Frame(lang_row, bg=BG_CARD)
        lang_info.pack(side="left", fill="x", expand=True)
        tk.Label(lang_info, text=tr("lang_label", self.lang), bg=BG_CARD, fg=FG,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(lang_info, text=tr("lang_restart_note", self.lang), bg=BG_CARD, fg=FG_MUTED,
                 font=("Segoe UI", 8)).pack(anchor="w")
        lang_labels = {
            "auto": tr("lang_auto", self.lang),
            "en": tr("lang_en", self.lang),
            "es": tr("lang_es", self.lang),
        }
        lang_keys = {label: key for key, label in lang_labels.items()}
        lang_var = self.variable("language")
        lang_display = tk.StringVar(value=lang_labels.get(lang_var.get(), lang_labels["auto"]))
        lang_combo = ttk.Combobox(lang_row, textvariable=lang_display,
                                  values=tuple(lang_labels.values()), state="readonly", width=22)
        lang_combo.pack(side="right", padx=(12, 0))
        lang_combo.bind("<<ComboboxSelected>>", lambda _: lang_var.set(lang_keys.get(lang_display.get(), "auto")))

        tools_outer, tools_inner = self._card(self.settings)
        tools_outer.pack(fill="x")
        tk.Label(tools_inner, text=tr("tools_title", self.lang), bg=BG_CARD, fg=FG,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 10))
        btn_row = tk.Frame(tools_inner, bg=BG_CARD)
        btn_row.pack(fill="x")
        ttk.Button(btn_row, text=tr("save_settings", self.lang), style="Primary.TButton",
                   command=self.save).pack(side="left")
        ttk.Button(btn_row, text=tr("prep_pluckomp", self.lang), style="Secondary.TButton",
                   command=self.prepare_pluckomp_ap).pack(side="left", padx=(8, 0))
        ttk.Button(btn_row, text=tr("dl_apworld", self.lang), style="Secondary.TButton",
                   command=self.download_latest_apworld).pack(side="left", padx=(8, 0))
        btn_row2 = tk.Frame(tools_inner, bg=BG_CARD)
        btn_row2.pack(fill="x", pady=(8, 0))
        ttk.Button(btn_row2, text=tr("open_diag", self.lang),
                   command=self.open_diagnostics).pack(side="left")
        ttk.Button(btn_row2, text=tr("open_patches", self.lang),
                   command=self.open_patches_dir).pack(side="left", padx=(8, 0))

    # ───────────────────────── Page 5: Log ─────────────────────────
    def build_logs(self):
        bar = tk.Frame(self.logs, bg=BG_MAIN)
        bar.pack(fill="x", pady=(0, 10))
        ttk.Button(bar, text=tr("copy_log", self.lang), command=self.copy_logs).pack(side="left")
        ttk.Button(bar, text=tr("clear_log", self.lang), command=self.clear_logs).pack(side="left", padx=(8, 0))
        ttk.Button(bar, text=tr("open_diag", self.lang),
                   command=self.open_diagnostics).pack(side="right")

        box_outer = tk.Frame(self.logs, bg=BG_INPUT, highlightbackground=BG_BORDER, highlightthickness=1)
        box_outer.pack(fill="both", expand=True)
        self.log_text = tk.Text(box_outer, bg=BG_INPUT, fg="#dce8f2", insertbackground="white",
                                wrap="word", state="disabled", borderwidth=0, padx=12, pady=10,
                                font=("Consolas", 9))
        self.log_text.tag_configure("error", foreground=ERR)
        self.log_text.tag_configure("ok", foreground=OK)
        self.log_text.tag_configure("info", foreground=TEAL)
        self.log_text.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(box_outer, orient="vertical", command=self.log_text.yview)
        scroll.pack(side="right", fill="y")
        self.log_text.configure(yscrollcommand=scroll.set)

    # ───────────────────────── Helpers & actions ─────────────────────────
    def update_path_health(self):
        required_keys = ("game", "exefs", "romfs")
        ok_count = 0
        total = len(required_keys)
        for key, (badge, marker) in self.path_badges.items():
            raw = self.variable(key).get().strip()
            path = Path(raw) if raw else None
            valid = bool(path and ((path / marker).is_file() if marker else path.exists()))
            if key in required_keys:
                badge.configure(fg=OK if valid else ERR, text="✓" if valid else "✗")
                if valid:
                    ok_count += 1
            else:
                badge.configure(fg=OK if valid else FG_DIM, text="✓" if valid else "○")
        if ok_count == total:
            self.paths_health.set(tr("paths_ready", self.lang, ok=ok_count, total=total))
            if hasattr(self, "health_label"):
                self.health_label.configure(fg=OK)
        else:
            self.paths_health.set(tr("paths_check", self.lang, ok=ok_count, total=total))
            if hasattr(self, "health_label"):
                self.health_label.configure(fg=WARN)

    def autodetect_pluckomp(self):
        chosen = filedialog.askdirectory(title=tr("dlg_select_pluckomp", self.lang))
        if not chosen:
            return
        base = Path(chosen)
        exefs = base / "work/extract/0100B7C00933A800/v393216/exefs"
        romfs = base / "work/extract/0100B7C00933A800/v393216/romfs"
        if not exefs.is_dir() or not romfs.is_dir():
            exefs = base / "work/extract/0100B7C00933A800/v327680/exefs"
            romfs = base / "work/extract/0100B7C00933A800/v327680/romfs"
        if not exefs.is_dir() or not romfs.is_dir():
            extract_root = base / "work/extract"
            if extract_root.is_dir():
                exefs = next((p for p in extract_root.rglob("exefs") if p.is_dir()), exefs)
                romfs = next((p for p in extract_root.rglob("romfs") if p.is_dir()), romfs)
        found = []
        if exefs.is_dir():
            self.variable("exefs").set(str(exefs))
            found.append("exefs")
        if romfs.is_dir():
            self.variable("romfs").set(str(romfs))
            found.append("romfs")
        exe_name = "pluckomp-ap.exe" if os.name == "nt" else "pluckomp-ap"
        ap_exe = ROOT / "build/pluckomp-ap-test" / exe_name
        if ap_exe.is_file():
            self.variable("game").set(str(ap_exe))
            found.append(exe_name)
        self.update_path_health()
        if found:
            self.save()
            msg = tr("dlg_pluckomp_found", self.lang, found=", ".join(found))
            if not ap_exe.is_file():
                msg += tr("dlg_pluckomp_need_build", self.lang)
            messagebox.showinfo(tr("dlg_pluckomp_found_title", self.lang), msg)
        else:
            messagebox.showwarning(
                tr("dlg_pluckomp_title", self.lang),
                tr("dlg_pluckomp_missing", self.lang),
            )

    def prepare_pluckomp_ap(self):
        if self.process and self.process.poll() is None:
            messagebox.showinfo(tr("dlg_pluckomp_title", self.lang), tr("dlg_stop_before_prep", self.lang))
            return
        install_dir = None
        exefs = self.variable("exefs").get().strip()
        if exefs:
            for parent in Path(exefs).resolve().parents:
                if (parent / "current.txt").is_file():
                    install_dir = parent
                    break
        if install_dir is None:
            chosen = filedialog.askdirectory(title=tr("dlg_select_pluckomp", self.lang))
            if not chosen:
                return
            install_dir = Path(chosen)
        exe_name = "pluckomp-ap.exe" if os.name == "nt" else "pluckomp-ap"
        self._set_status(tr("status_prep_pluckomp", self.lang), WARN)
        self.tabs.select(5)
        self.events.put(tr("log_pluckomp_start", self.lang, dir=install_dir))

        def worker():
            try:
                from tools.build_pluckomp_ap import build_pluckomp_ap
                target = str(
                    build_pluckomp_ap(
                        install_dir,
                        ROOT,
                        output_name=exe_name,
                        native_dir=RESOURCES / "native",
                        log=self.events.put,
                    )
                )
                self.events.put(tr("log_pluckomp_ok", self.lang, target=target))
                self.root.after(0, lambda t=target: (
                    self.variable("game").set(t),
                    self.update_path_health(),
                    self._refresh_recomp_notice(),
                    self.save(),
                    self._set_status(tr("status_pluckomp_ready", self.lang), OK),
                    messagebox.showinfo(tr("dlg_pluckomp_title", self.lang), tr("dlg_build_done", self.lang, path=t)),
                ))
            except (OSError, RuntimeError) as exc:
                self.events.put(f"[Pluckomp AP] Error: {exc}\n")
                self.root.after(0, lambda e=exc: (
                    self._set_status(tr("status_pluckomp_err", self.lang), ERR),
                    messagebox.showerror(tr("dlg_pluckomp_title", self.lang), str(e)),
                ))

        threading.Thread(target=worker, daemon=True).start()

    def download_latest_apworld(self):
        """Fetch the newest pikmin4.apworld from GitHub Releases (including pre-releases)."""
        import hashlib
        import io

        ap_dir = self.variable("ap_root").get().strip()
        destination = None
        if ap_dir:
            ap_path = Path(ap_dir)
            if (ap_path / "custom_worlds").is_dir() or (ap_path / "CommonClient.py").is_file():
                destination = ap_path / "custom_worlds" / "pikmin4.apworld"
        if destination is None:
            chosen = filedialog.asksaveasfilename(
                title=tr("dl_apworld_save_title", self.lang),
                initialdir=str(ROOT),
                initialfile="pikmin4.apworld",
                defaultextension=".apworld",
                filetypes=[("APWorld", "*.apworld"), (tr("dlg_all_files", self.lang), "*.*")],
            )
            if not chosen:
                return
            destination = Path(chosen)

        api_url = "https://api.github.com/repos/kerionele2-cmd/Pikmin4-Archipelago/releases?per_page=10"
        self._set_status(tr("status_dl_apworld", self.lang), WARN)
        self.tabs.select(5)
        self.events.put(tr("dl_apworld_checking", self.lang))

        def worker():
            try:
                req = urllib.request.Request(
                    api_url,
                    headers={
                        "User-Agent": "Pikmin4-Archipelago-Launcher",
                        "Accept": "application/vnd.github+json",
                    },
                )
                with urllib.request.urlopen(req, timeout=15) as resp:
                    releases = json.loads(resp.read().decode("utf-8"))
                chosen_tag = None
                chosen_url = None
                chosen_size = 0
                for rel in releases if isinstance(releases, list) else ():
                    if rel.get("draft"):
                        continue
                    for asset in rel.get("assets") or ():
                        if asset.get("name") == "pikmin4.apworld":
                            chosen_tag = str(rel.get("tag_name") or "latest")
                            chosen_url = str(asset.get("browser_download_url") or "")
                            chosen_size = int(asset.get("size") or 0)
                            break
                    if chosen_url:
                        break
                if not chosen_url or not chosen_url.startswith("https://github.com/"):
                    raise RuntimeError(tr("dl_apworld_none", self.lang))

                self.events.put(tr("dl_apworld_downloading", self.lang, tag=chosen_tag, size=chosen_size))
                dl_req = urllib.request.Request(
                    chosen_url,
                    headers={"User-Agent": "Pikmin4-Archipelago-Launcher"},
                )
                with urllib.request.urlopen(dl_req, timeout=30) as resp:
                    payload = resp.read()

                # Validate zip integrity and read embedded world_version.
                world_ver = "?"
                with zipfile.ZipFile(io.BytesIO(payload), "r") as zf:
                    manifest_name = next((n for n in zf.namelist() if n.endswith("archipelago.json")), None)
                    if manifest_name is None:
                        raise RuntimeError("Downloaded file is not a valid pikmin4.apworld archive.")
                    meta = json.loads(zf.read(manifest_name).decode("utf-8"))
                    world_ver = str(meta.get("world_version") or "?")

                if destination.is_file() and hashlib.sha256(destination.read_bytes()).digest() == hashlib.sha256(payload).digest():
                    msg = tr("dl_apworld_uptodate", self.lang, tag=chosen_tag, ver=world_ver, path=destination)
                    self.events.put(f"[APWorld] {msg}\n")
                    self.root.after(0, lambda m=msg: (
                        self._set_status(tr("status_apworld_ok", self.lang), OK),
                        messagebox.showinfo(tr("dlg_apworld_title", self.lang), m),
                    ))
                    return

                destination.parent.mkdir(parents=True, exist_ok=True)
                tmp = destination.with_suffix(".apworld.tmp")
                tmp.write_bytes(payload)
                os.replace(tmp, destination)
                msg = tr("dl_apworld_done", self.lang, tag=chosen_tag, ver=world_ver, path=destination)
                self.events.put(f"[APWorld] {msg}\n")
                self.root.after(0, lambda m=msg: (
                    self._set_status(tr("status_apworld_ok", self.lang), OK),
                    messagebox.showinfo(tr("dlg_apworld_title", self.lang), m),
                ))
            except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, urllib.error.URLError) as exc:
                err_msg = tr("dl_apworld_err", self.lang, err=exc)
                self.events.put(f"[APWorld] Error: {exc}\n")
                self.root.after(0, lambda m=err_msg: (
                    self._set_status(tr("status_apworld_err", self.lang), ERR),
                    messagebox.showerror(tr("dlg_apworld_title", self.lang), m),
                ))

        threading.Thread(target=worker, daemon=True).start()

    @staticmethod
    def _find_compatible_ap_python():
        """Return path to a Python 3.11-3.13 interpreter (required by Archipelago 0.6.8), or None."""
        candidates = []
        for name in ("python3.13", "python3.12", "python3.11", "python3", "python"):
            found = shutil.which(name)
            if found and found not in candidates:
                candidates.append(found)
        if not getattr(sys, "frozen", False) and sys.executable not in candidates:
            candidates.append(sys.executable)
        for cand in candidates:
            try:
                out = subprocess.check_output(
                    [cand, "-c", "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')"],
                    text=True, stderr=subprocess.DEVNULL, timeout=5,
                ).strip()
                major, minor = (int(x) for x in out.split(".")[:2])
                if major == 3 and 11 <= minor <= 13:
                    return cand
            except (OSError, ValueError, subprocess.SubprocessError):
                continue
        return None

    def prepare_archipelago(self):
        """Download official Archipelago 0.6.8 source, create a venv, and install client deps."""
        if self.process and self.process.poll() is None:
            messagebox.showinfo(tr("dlg_ap_title", self.lang), tr("dlg_stop_before_ap", self.lang))
            return
        base_py = self._find_compatible_ap_python()
        if not base_py:
            messagebox.showerror(
                tr("dlg_bad_python_title", self.lang),
                tr("dlg_bad_python", self.lang),
            )
            return
        if not messagebox.askyesno(
            tr("prep_ap", self.lang),
            tr("dlg_prep_ap_confirm", self.lang, py=base_py),
        ):
            return
        import urllib.request
        ap_dir = ROOT / "build" / "archipelago"
        venv_dir = ap_dir / ".venv"
        venv_py = venv_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        url = "https://github.com/ArchipelagoMW/Archipelago/archive/refs/tags/0.6.8.zip"
        self._set_status(tr("status_prep_ap", self.lang), WARN)
        self.tabs.select(5)
        self.events.put(f"[Archipelago] Downloading {url}…\n")

        def worker():
            try:
                ap_dir.parent.mkdir(parents=True, exist_ok=True)
                if not (ap_dir / "CommonClient.py").is_file():
                    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tmp:
                        zip_path = Path(tmp.name)
                    try:
                        urllib.request.urlretrieve(url, zip_path)
                        self.events.put("[Archipelago] Extracting…\n")
                        with tempfile.TemporaryDirectory() as extract_tmp:
                            with zipfile.ZipFile(zip_path, "r") as zf:
                                zf.extractall(extract_tmp)
                            inner = Path(extract_tmp) / "Archipelago-0.6.8"
                            if not inner.is_dir():
                                raise RuntimeError("Downloaded ZIP does not contain Archipelago-0.6.8.")
                            if ap_dir.exists():
                                shutil.rmtree(ap_dir)
                            shutil.move(str(inner), str(ap_dir))
                    finally:
                        zip_path.unlink(missing_ok=True)
                if not venv_py.is_file():
                    self.events.put("[Archipelago] Creating virtual environment (.venv)…\n")
                    subprocess.run([base_py, "-m", "venv", str(venv_dir)], check=True, **self.hidden())
                self.events.put("[Archipelago] Installing 0.6.8 client dependencies…\n")
                proc = subprocess.Popen(
                    [
                        str(venv_py), "-m", "pip", "install",
                        "websockets==13.1", "PyYAML==6.0.3", "typing_extensions==4.15.0",
                        "platformdirs==4.10.1", "colorama==0.4.6", "certifi==2026.2.25",
                        "pathspec==1.0.4", "bsdiff4==1.2.6", "schema==0.7.8",
                        "jellyfish==1.2.1", "jinja2==3.1.6", "orjson==3.11.7",
                    ],
                    cwd=ap_dir, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", errors="replace", **self.hidden(),
                )
                for line in proc.stdout:
                    self.events.put(line)
                code = proc.wait()
                if code != 0:
                    raise RuntimeError(f"pip exited with code {code}.")
                self.events.put(f"[Archipelago] Ready at {ap_dir}\n")
                self.root.after(0, lambda: (
                    self.variable("ap_root").set(str(ap_dir)),
                    self.variable("python").set(str(venv_py)),
                    self.update_path_health(),
                    self.save(),
                    self._set_status(tr("status_ap_ready", self.lang), OK),
                    messagebox.showinfo(tr("dlg_ap_title", self.lang), tr("dlg_ap_done", self.lang, path=ap_dir)),
                ))
            except Exception as exc:
                self.events.put(f"[Archipelago] Error: {exc}\n")
                self.root.after(0, lambda e=exc: (
                    self._set_status(tr("status_ap_err", self.lang), ERR),
                    messagebox.showerror(tr("dlg_ap_title", self.lang), tr("dlg_ap_failed", self.lang, err=e)),
                ))

        threading.Thread(target=worker, daemon=True).start()

    def copy_logs(self):
        content = self.log_text.get("1.0", "end-1c")
        self.root.clipboard_clear()
        self.root.clipboard_append(content)
        self._set_status(tr("status_log_copied", self.lang), OK)

    def clear_logs(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def open_patches_dir(self):
        folder = ROOT / "build" / "patches"
        folder.mkdir(parents=True, exist_ok=True)
        try:
            open_path(folder)
        except OSError as exc:
            messagebox.showerror(tr("dlg_patches_title", self.lang), str(exc))

    def open_diagnostics(self):
        bridge = getattr(self, "active_bridge", None)
        if not bridge or not Path(bridge).is_dir():
            messagebox.showinfo(tr("dlg_diag_title", self.lang), tr("dlg_diag_need_game", self.lang))
            return
        try:
            open_path(bridge)
        except OSError as exc:
            messagebox.showerror(tr("dlg_diag_title", self.lang), str(exc))

    def refresh_games(self):
        self.game_list.delete(*self.game_list.get_children())
        self.game_metadata.clear()
        folder = ROOT / "build/profiles"
        if not folder.exists():
            return
        for profile in sorted(folder.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not profile.is_dir() or len(profile.name) != 16 or any(c not in "0123456789abcdef" for c in profile.name):
                continue
            meta = read_json(profile / "p4ap-profile.json")
            if not meta:
                journal = read_json(profile / "p4ap/checks.json")
                meta = {"session": journal.get("session", {})}
            self.game_metadata[profile.name] = meta
            self.game_list.insert("", "end", iid=profile.name, values=(
                meta.get("session", {}).get("seed", profile.name),
                meta.get("name", tr("unknown", self.lang)),
                meta.get("server", tr("no_data", self.lang))))

    def play_game(self):
        selection = self.game_list.selection()
        if not selection or (self.process and self.process.poll() is None):
            return
        key = selection[0]
        meta = self.game_metadata[key]
        if not meta.get("server") or not meta.get("name"):
            messagebox.showinfo(tr("dlg_old_game_title", self.lang), tr("dlg_old_game", self.lang))
            return
        self.variable("server").set(meta["server"])
        self.variable("name").set(meta["name"])
        self.selected_profile = key
        try:
            self.start(False)
        finally:
            self.selected_profile = None

    def delete_game(self):
        selection = self.game_list.selection()
        if not selection or (self.process and self.process.poll() is None):
            return
        key = selection[0]
        if not messagebox.askyesno(tr("dlg_delete_title", self.lang), tr("dlg_delete_confirm", self.lang)):
            return
        root = (ROOT / "build/profiles").resolve()
        profile = (root / key).resolve()
        if profile.parent != root or profile.name != key or profile.is_symlink():
            return
        try:
            shutil.rmtree(profile)
        except OSError as exc:
            messagebox.showerror(tr("dlg_delete_title", self.lang), str(exc))
        self.refresh_games()

    def render_tracker(self):
        if not hasattr(self, "locations"):
            return
        rows = self.tracker_data.get("locations", [])
        done = sum(bool(row.get("checked")) for row in rows)
        percent = 100 * done / len(rows) if rows else 0
        self._progress_pct = percent
        self._paint_progress_bar()
        self.metric_values[0].set(f"{done} / {len(rows)}" if rows else "—")
        self.metric_values[1].set(f"{percent:.0f}%" if rows else "—")
        self.metric_values[2].set(tr("goal_complete", self.lang) if self.tracker_data.get("goal_reached") else
                                  (tr("goal_in_progress", self.lang) if rows else "—"))
        goal = tr("goal_reached_suffix", self.lang) if self.tracker_data.get("goal_reached") else ""
        config = self.tracker_data.get("goal") or {}
        if config.get("type") in ("treasure_hunt", "progressive_areas", "expand_field"):
            target = config.get("token_id", config.get("item_id"))
            count = sum(i["count"] for i in self.tracker_data.get("inventory", []) if i.get("id") == target)
            goal += tr("goal_progress_suffix", self.lang, count=count, req=config.get("required", "?"))
        elif config.get("type") in ("rescue_olimar", "olimar_shipwreck", "defeat_louie"):
            label = tr("goal_name_" + config["type"], self.lang)
            goal += tr("goal_meta_suffix", self.lang, label=label)
        elif config.get("type") == "unlock_areas":
            ids = set(config.get("item_ids", []))
            owned = {i.get("id") for i in self.tracker_data.get("inventory", [])}
            req = config.get("required")
            need = req if (type(req) is int and req > 0) else len(ids)
            goal += tr("goal_areas_suffix", self.lang, cur=len(ids & owned), req=need)
        self.summary.set(
            tr("goal_summary_fmt", self.lang, done=done, total=len(rows), goal=goal)
            if rows else tr("goal_summary_empty", self.lang)
        )
        query = self.search.get().casefold()
        mode_key = self._filter_by_display.get(self.filter.get(), "all")
        area = self.area.get()
        selected_cat_display = self.category.get()
        selected_cat_key = self._cat_by_display.get(selected_cat_display)
        inv_counts = inventory_counts(self.tracker_data.get("inventory", []))
        self._update_item_badges(inv_counts)
        story_comps = self.tracker_data.get("story_components")
        goal_cfg = self.tracker_data.get("goal")
        active_areas = self.tracker_data.get("areas")
        dandori_preset = self.tracker_data.get("dandori_preset")
        visible = []
        for r in rows:
            loc_id = r["id"]
            name = r["name"]
            checked = bool(r.get("checked"))
            cat_raw = r.get("category", "General")
            cat_disp = self._cat_labels.get(cat_raw, cat_raw)
            if query not in name.casefold():
                continue
            if selected_cat_display != self._all_cats_label and cat_raw != selected_cat_key and cat_raw != selected_cat_display:
                continue
            if area != self._all_areas_label and name.split(" - ", 1)[0] != area:
                continue
            coord_info = self.marker_coords.get(loc_id)
            state, missing = evaluate_location(
                name, cat_raw, checked, inv_counts,
                goal=goal_cfg, story_components=story_comps,
                coord_map=coord_info[3] if coord_info else "",
                coord_pos=(coord_info[0], coord_info[1]) if coord_info else None,
                active_areas=active_areas,
                dandori_preset=dandori_preset,
            )
            if mode_key == "done" and state != "done":
                continue
            if mode_key == "pending" and state == "done":
                continue
            if mode_key == "accessible" and state != "accessible":
                continue
            if mode_key == "blocked" and state != "blocked":
                continue
            visible.append((loc_id, name, checked, cat_disp, state, missing))
        signature = (visible, self.tracker_data.get("inventory", []))
        if signature == self.last_rows:
            return
        self.last_rows = signature
        state_labels = {
            "done": tr("state_done", self.lang),
            "accessible": tr("state_accessible", self.lang),
            "blocked": tr("state_blocked", self.lang),
        }
        self.locations.delete(*self.locations.get_children())
        for location_id, name, checked, cat_disp, state, _missing in visible:
            self.locations.insert("", "end", iid=str(location_id),
                                  values=(state_labels[state], cat_disp, name),
                                  tags=(state,))
        self.inventory.delete(0, "end")
        for item in self.tracker_data.get("inventory", []):
            self.inventory.insert("end", f'{item["count"]} × {item["name"]}')
        self._map_visible = visible
        self._refresh_map_choices()
        self.render_map()

    @staticmethod
    def _load_marker_coords(lang="en"):
        base = next((p for p in (ROOT / "worlds/pikmin4", RESOURCES / "worlds/pikmin4") if p.is_dir()), None)
        if base is None:
            return {}
        coords = {}
        sources = (
            ("treasures.json", "treasures"),
            ("treasure_candidates.json", "treasures"),
            ("story_catalog.json", "markers"),
            ("exploration_catalog.json", "markers"),
            ("world_checks.json", "markers"),
        )
        for filename, key in sources:
            path = base / filename
            if not path.is_file():
                continue
            try:
                items = json.loads(path.read_text(encoding="utf-8")).get(key, [])
            except (OSError, ValueError):
                continue
            for item in items:
                pos = item.get("position")
                loc_id = item.get("id")
                if not isinstance(loc_id, int) or not isinstance(pos, dict):
                    continue
                x, y = pos.get("x"), pos.get("y")
                if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                    continue
                raw_map = str(item.get("map") or item.get("group") or item.get("area") or "Unknown")
                map_label = format_map_label(raw_map.replace(".json", ""), lang=lang)
                area_label = str(item.get("area") or item.get("group") or "")
                coords[loc_id] = (float(x), float(y), float(pos.get("z", 0.0)), map_label, area_label)
        return coords

    def _paint_progress_bar(self):
        cv = getattr(self, "progress", None)
        if cv is None or not cv.winfo_exists():
            return
        w = cv.winfo_width()
        h = cv.winfo_height()
        if w <= 2 or h <= 2:
            return
        cv.delete("all")
        pct = max(0.0, min(100.0, float(getattr(self, "_progress_pct", 0.0))))
        fill_w = int(round((pct / 100.0) * w))
        if fill_w > 0:
            col = ACCENT if pct < 100.0 else TEAL
            cv.create_rectangle(0, 0, fill_w, h, fill=col, outline="")
            if fill_w > 12:
                cv.create_rectangle(fill_w - min(fill_w, fill_w // 3), 0, fill_w, h, fill=TEAL, outline="")
            cv.create_line(0, 1, fill_w, 1, fill="#d8f5a2" if pct < 100.0 else "#96f2d7")

    def _update_item_badges(self, counts: dict[str, int]):
        if not hasattr(self, "item_badges"):
            return
        for item_name, (lbl, active_color) in self.item_badges.items():
            if item_name == "Progressive Oatchi":
                tier = oatchi_tier(counts)
                lbl.configure(text=f"Oatchi {tier}/3" if tier > 0 else "Oatchi")
                owned = tier > 0
            else:
                owned = counts.get(item_name, 0) > 0
            if owned:
                lbl.configure(bg=active_color, fg="#0d141b", highlightbackground=active_color)
            else:
                lbl.configure(bg="#1b2633", fg="#5b7085", highlightbackground="#263547")
        fl = min(8, counts.get("Flarlic", 0))
        cap = field_cap_from_counts(counts)
        self.flarlic_badge_var.set(tr("flarlic_badge", self.lang, cur=fl, cap=cap))
        self.flarlic_badge.configure(bg="#27443d" if fl > 0 else "#1b2633", fg=ACCENT if fl >= 8 else TEAL)

    def jump_to_selected_on_map(self):
        selected = self.locations.selection()
        if not selected:
            return
        loc_id = int(selected[0])
        info = self.marker_coords.get(loc_id)
        if not info:
            self._set_status(tr("status_no_coords", self.lang), WARN)
            return
        self._map_selected_id = loc_id
        self.map_choice.set(info[3])
        self.tracker_views.select(1)
        self.root.update_idletasks()
        # Center on the selected marker
        w = max(self.map_canvas.winfo_width(), 100)
        h = max(self.map_canvas.winfo_height(), 100)
        self.map_view["auto"] = True
        self.render_map()
        scale = self.map_view["scale"]
        self.map_view["offset_x"] = w / 2 - info[0] * scale
        self.map_view["offset_y"] = h / 2 + info[1] * scale
        self.map_view["auto"] = False
        self.render_map()

    def _refresh_map_choices(self):
        if not hasattr(self, "map_box"):
            return
        counts = {}
        for row in self._map_visible:
            info = self.marker_coords.get(row[0])
            if not info:
                continue
            counts[info[3]] = counts.get(info[3], 0) + 1
        choices = sorted(counts.keys(), key=lambda m: (-counts[m], m))
        self.map_box["values"] = choices
        current = self.map_choice.get()
        if choices and current not in counts:
            self.map_view["auto"] = True
            self.map_choice.set(choices[0])
        elif not choices:
            self.map_choice.set("")

    def _reset_map_view(self):
        self.map_view["auto"] = True
        self.map_view["drag"] = None
        self.render_map()

    def _current_map_points(self):
        chosen = self.map_choice.get()
        if not chosen:
            return []
        pts = []
        for row in self._map_visible:
            loc_id, name, checked, category, state, missing = row
            info = self.marker_coords.get(loc_id)
            if not info or info[3] != chosen:
                continue
            pts.append((loc_id, name, checked, category, state, missing, info[0], info[1]))
        return pts

    def render_map(self):
        if not hasattr(self, "map_canvas"):
            return
        canvas = self.map_canvas
        canvas.delete("all")
        self._map_points = []
        self._map_landmarks = []
        w = max(canvas.winfo_width(), 100)
        h = max(canvas.winfo_height(), 100)
        # Subtle grid background
        step = 48
        for gx in range(0, w, step):
            canvas.create_line(gx, 0, gx, h, fill="#16212e")
        for gy in range(0, h, step):
            canvas.create_line(0, gy, w, gy, fill="#16212e")
        pts = self._current_map_points()
        st = tracker_stats(pts)
        self.map_count.set(tr("map_stats", self.lang, acc=st["accessible"], blk=st["blocked"], done=st["done"]))
        chosen_label = self.map_choice.get()
        romfs_var = self.values.get("romfs")
        romfs_path = romfs_var.get().strip() if romfs_var is not None else str(self.config.get("romfs") or "").strip()
        radar = self.radar_maps.get(romfs_path, chosen_label) if chosen_label else None
        if not pts and radar is None:
            msg = tr("map_no_coords", self.lang) if self.tracker_data.get("locations") else tr("map_empty", self.lang)
            canvas.create_text(w / 2, h / 2, text=msg, fill=FG_MUTED, font=("Segoe UI", 10))
            return
        # Match Pikmin 4's DT_UIRadarTextureParameter DefaultAngle = -90.0 (all 132 maps):
        # rotate raw radar texture 90 deg clockwise so screen +X = world +X (North), screen +Y = world +Y (East).
        if self.map_view["auto"]:
            rxs = [p[6] for p in pts]
            rys = [p[7] for p in pts]
            if radar is not None:
                from PIL import Image
                r_img, cs, rox, roy, _scene = radar
                r_rot = r_img.transpose(Image.ROTATE_270)
                bbox = r_rot.getbbox()
                if bbox:
                    iw, ih = r_rot.size
                    u0, v0, u1, v1 = bbox[0] / iw, bbox[1] / ih, bbox[2] / iw, bbox[3] / ih
                    rxs.extend((rox + (u0 - 0.5) * cs, rox + (u1 - 0.5) * cs))
                    rys.extend((roy + (v0 - 0.5) * cs, roy + (v1 - 0.5) * cs))
                else:
                    rxs.extend((rox - cs / 2, rox + cs / 2))
                    rys.extend((roy - cs / 2, roy + cs / 2))
            min_x, max_x = min(rxs), max(rxs)
            min_y, max_y = min(rys), max(rys)
            cx = (min_x + max_x) / 2
            cy = (min_y + max_y) / 2
            span_x = max(max_x - min_x, 100.0)
            span_y = max(max_y - min_y, 100.0)
            scale = min((w - 48) / span_x, (h - 56) / span_y)
            self.map_view["scale"] = scale
            self.map_view["offset_x"] = w / 2 - cx * scale
            self.map_view["offset_y"] = h / 2 - cy * scale
            self.map_view["auto"] = False
        scale = self.map_view["scale"]
        ox = self.map_view["offset_x"]
        oy = self.map_view["offset_y"]
        if radar is not None:
            try:
                from PIL import Image, ImageTk
                r_img, cs, rox, roy, scene = radar
                r_rot = r_img.transpose(Image.ROTATE_270)
                iw, ih = r_rot.size
                rx_left = rox - cs / 2
                ry_top = roy - cs / 2
                tx0 = rx_left * scale + ox
                ty0 = ry_top * scale + oy
                tw = cs * scale
                th = cs * scale
                # Crop only the visible region so deep zoom stays crisp and instant.
                vx0 = max(0, int(tx0))
                vy0 = max(0, int(ty0))
                vx1 = min(w, int(tx0 + tw + 1))
                vy1 = min(h, int(ty0 + th + 1))
                if vx1 > vx0 and vy1 > vy0 and tw > 1 and th > 1:
                    sx0 = max(0.0, min(iw, (vx0 - tx0) / tw * iw))
                    sy0 = max(0.0, min(ih, (vy0 - ty0) / th * ih))
                    sx1 = max(sx0 + 1.0, min(iw, (vx1 - tx0) / tw * iw))
                    sy1 = max(sy0 + 1.0, min(ih, (vy1 - ty0) / th * ih))
                    dx0 = max(0, int(round(tx0 + (sx0 / iw) * tw)))
                    dy0 = max(0, int(round(ty0 + (sy0 / ih) * th)))
                    dw = max(1, int(round(((sx1 - sx0) / iw) * tw)))
                    dh = max(1, int(round(((sy1 - sy0) / ih) * th)))
                    key = (scene, int(round(sx0)), int(round(sy0)), int(round(sx1)), int(round(sy1)), dw, dh,
                           bool(getattr(self, "map_show_landmarks", None) is None or self.map_show_landmarks.get()))
                    if key != self._radar_photo_key:
                        base_img = r_rot
                        if (scene.startswith("Area") or scene.startswith("Cave")) and key[-1]:
                            base_img = self.radar_maps.get_water_composited(romfs_path, chosen_label, r_rot, cs, rox, roy)
                        cropped = base_img.crop((sx0, sy0, sx1, sy1)).resize((dw, dh), Image.BILINEAR)
                        self._radar_photo = ImageTk.PhotoImage(cropped)
                        self._radar_photo_key = key
                    canvas.create_image(dx0, dy0, anchor="nw", image=self._radar_photo)
            except (ImportError, OSError, ValueError):
                pass
        # Draw RomFS surface landmarks (caves, gates, bridges, walls, drains, poison) under check dots.
        if getattr(self, "map_show_landmarks", None) is None or self.map_show_landmarks.get():
            lms = self.radar_maps.get_landmarks(romfs_path, chosen_label) if chosen_label else []
            inv_counts = inventory_counts(self.tracker_data.get("inventory", []))
            for lm in lms:
                lsx = lm["x"] * scale + ox
                lsy = lm["y"] * scale + oy
                if lsx < -20 or lsx > w + 20 or lsy < -20 or lsy > h + 20:
                    continue
                kind = lm["kind"]
                sub = lm["subtype"]
                dest = lm.get("dest", "")
                self._map_landmarks.append((lsx, lsy, lm))
                if kind == "cave":
                    outline = "#0d141c"
                    if dest:
                        from tools.tracker_logic import CAVE_NAMES
                        k_name = f"{CAVE_NAMES.get(dest, dest)} Key"
                        has_k = (inv_counts.get(k_name, 0) > 0
                                 or inv_counts.get(f"{dest} Key", 0) > 0
                                 or inv_counts.get("Experimental Cave Access", 0) > 0
                                 or (sub == "gray" and inv_counts.get("Dandori Challenges Key", 0) > 0)
                                 or (sub == "orange" and inv_counts.get("Dandori Battles Key", 0) > 0))
                        outline = "#51cf66" if has_k else "#ff6b6b"
                    ico = self.map_icons.cave_tk(sub, outline, size=22)
                    if ico is not None:
                        canvas.create_image(lsx, lsy, image=ico)
                    else:
                        base_col = {"blue": "#339af0", "gray": "#868e96", "orange": "#ff922b"}.get(sub, "#339af0")
                        canvas.create_oval(lsx - 8, lsy - 8, lsx + 8, lsy + 8, fill=base_col, outline=outline, width=2)
                elif kind == "gate":
                    ico = self.map_icons.gate_tk(sub, size=19)
                    if ico is not None:
                        canvas.create_image(lsx, lsy, image=ico)
                    else:
                        canvas.create_polygon(lsx, lsy - 6, lsx + 6, lsy, lsx, lsy + 6, lsx - 6, lsy,
                                              fill="#ffd43b", outline="#0d141c", width=1)
                elif kind in ("bridge", "wall", "drain", "poison", "pot", "bag", "material", "jelly", "geyser"):
                    ico = self.map_icons.prop_tk(kind, size=18 if kind in ("bridge", "wall", "pot") else 16)
                    if ico is not None:
                        canvas.create_image(lsx, lsy, image=ico)
                    else:
                        canvas.create_oval(lsx - 4, lsy - 4, lsx + 4, lsy + 4, fill="#e8a87c", outline="#0d141c", width=1)
                elif kind == "onion":
                    ico = self.map_icons.onion_tk(romfs_path, sub, size=24, framed=True)
                    if ico is not None:
                        canvas.create_image(lsx, lsy, image=ico)
                    else:
                        canvas.create_oval(lsx - 6, lsy - 6, lsx + 6, lsy + 6, fill="#ffe066", outline="#0d141c", width=1)
        state_colors = {
            "accessible": "#40c057",
            "blocked": "#fa5252",
            "done": "#495057",
        }
        # Draw done first, then accessible, then blocked on top so locked checks stay visible.
        order = {"done": 0, "accessible": 1, "blocked": 2}
        for loc_id, name, checked, category, state, missing, x, y in sorted(pts, key=lambda p: order.get(p[4], 1)):
            sx = x * scale + ox
            sy = y * scale + oy
            self._map_points.append((sx, sy, loc_id, name, checked, category, state, missing))
            if sx < -20 or sx > w + 20 or sy < -20 or sy > h + 20:
                continue
            hi = loc_id in (self._map_selected_id, self._map_hover_id)
            pin_size = 18 if loc_id == self._map_selected_id else (16 if loc_id == self._map_hover_id else 13)
            pin = self.map_icons.pin_tk(state, highlighted=hi, size=pin_size)
            if pin is not None:
                canvas.create_image(sx, sy, image=pin)
            else:
                r = 6 if loc_id == self._map_selected_id else (5 if loc_id == self._map_hover_id else 4)
                fill = state_colors.get(state, "#ced4da")
                outline = "#ffffff" if hi else "#0d141c"
                canvas.create_oval(sx - r, sy - r, sx + r, sy + r, fill=fill, outline=outline, width=2 if hi else 1)
        # Draw live player marker on top when on the matching map/area.
        if self._player_pos is not None:
            p_lvl, px, py, _pz = self._player_pos
            p_scene = extract_scene_code(p_lvl) or p_lvl.upper()
            c_scene = extract_scene_code(chosen_label) or chosen_label.upper()
            lvl_up = p_lvl.upper()
            same_map = (
                p_scene.upper() == c_scene.upper()
                or (lvl_up.startswith("AREA") and c_scene.upper() == lvl_up)
            )
            if same_map:
                psx = px * scale + ox
                psy = py * scale + oy
                if -20 <= psx <= w + 20 and -20 <= psy <= h + 20:
                    canvas.create_oval(psx - 13, psy - 13, psx + 13, psy + 13, outline="#ffd43b", width=1)
                    canvas.create_oval(psx - 9, psy - 9, psx + 9, psy + 9, outline="#fff3bf", width=2)
                    canvas.create_oval(psx - 5, psy - 5, psx + 5, psy + 5, fill="#ffd43b", outline="#0d141c", width=2)
        self._draw_map_tooltip(canvas, w, h, romfs_path)

    def _hit_test_map(self, event):
        best = None
        best_d2 = 12 * 12
        for sx, sy, loc_id, name, checked, category, state, missing in self._map_points:
            d2 = (sx - event.x) ** 2 + (sy - event.y) ** 2
            if d2 <= best_d2:
                best_d2 = d2
                best = (loc_id, name, checked, category, state, missing)
        return best

    def _format_map_point(self, hit, prefix=""):
        state_label = {
            "done": tr("state_done", self.lang),
            "accessible": tr("state_accessible", self.lang),
            "blocked": tr("state_blocked", self.lang),
        }.get(hit[4], "")
        extra = f" · {tr('missing_prefix', self.lang)}: {', '.join(hit[5])}" if hit[5] else ""
        coord_info = self.marker_coords.get(hit[0])
        notes = describe_location_notes(hit[1], coord_info[3] if coord_info else "", lang=self.lang)
        note_str = f" · {notes}" if notes else ""
        return f"{prefix}[{hit[3]} · {state_label}] {hit[1]}{note_str}{extra}"

    def _hit_test_landmark(self, event):
        best = None
        best_d2 = 11 * 11
        for sx, sy, lm in getattr(self, "_map_landmarks", ()):
            d2 = (sx - event.x) ** 2 + (sy - event.y) ** 2
            if d2 <= best_d2:
                best_d2 = d2
                best = lm
        return best

    def _format_landmark(self, lm):
        es = self.lang == "es"
        kind = lm["kind"]
        sub = lm["subtype"]
        dest = lm.get("dest", "")
        if kind == "cave":
            from tools.tracker_logic import CAVE_NAMES
            label = {"blue": "Cueva" if es else "Cave",
                     "gray": "Desafío Dandori" if es else "Dandori Challenge",
                     "orange": "Batalla Dandori" if es else "Dandori Battle"}.get(sub, "Cueva")
            cname = CAVE_NAMES.get(dest, dest) if dest else ""
            title = f"{label}: {cname} ({dest})" if cname else (f"{label} ({dest})" if dest else label)
            return title
        if kind == "gate":
            names = {
                "electric": ("Puerta eléctrica (Yellow Onion)", "Electric gate (Yellow Onion)"),
                "ice": ("Puerta de hielo (Ice Onion)", "Ice gate (Ice Onion)"),
                "bomb": ("Muro reforzado (Bombas)", "Reinforced wall (Bombs)"),
                "crystal": ("Puerta de cristal (Rock Onion)", "Crystal gate (Rock Onion)"),
                "dirt": ("Muro de tierra", "Dirt wall"),
            }.get(sub, ("Puerta", "Gate"))
            return names[0] if es else names[1]
        if kind == "bridge":
            return "Puente flexible (Raw Material)" if es else "Clay bridge (Raw Material)"
        if kind == "wall":
            return "Muro escalable (Raw Material)" if es else "Climbing wall (Raw Material)"
        if kind == "drain":
            return "Desagüe" if es else "Water drain"
        if kind == "poison":
            return "Geyser venenoso (White Onion)" if es else "Poison spout (White Onion)"
        if kind == "pot":
            return "Jarrón rompible" if es else "Breakable pot"
        if kind == "bag":
            return "Bolsa / caja empujable" if es else "Pushable bag / box"
        if kind == "material":
            return "Materiales (Raw Material)" if es else "Raw Material pile"
        if kind == "jelly":
            return "Hidrogelatina (Ice Onion)" if es else "Hydro Jelly (Ice Onion)"
        if kind == "geyser":
            return "Géiser" if es else "Geyser"
        if kind == "onion":
            o_name = {
                "yellow": ("Cebolla Amarilla", "Yellow Onion"),
                "blue": ("Cebolla Azul", "Blue Onion"),
                "ice": ("Cebolla Hielo", "Ice Onion"),
                "rock": ("Cebolla Roca", "Rock Onion"),
                "wing": ("Cebolla Alada", "Winged Onion"),
                "white": ("Cebolla Blanca", "White Onion"),
                "purple": ("Cebolla Morada", "Purple Onion"),
                "flarlic": ("Flarlic (+10 Pikmin)", "Flarlic (+10 Pikmin)"),
            }.get(sub, ("Cebolla", "Onion"))
            return o_name[0] if es else o_name[1]
        return kind

    def _draw_map_tooltip(self, canvas, cw: int, ch: int, romfs_path: str):
        hover_pt = None
        if self._map_hover_id is not None:
            for item in self._map_points:
                if item[2] == self._map_hover_id:
                    hover_pt = item
                    break
        lm = self._map_hover_lm if hover_pt is None else None
        if hover_pt is None and lm is None:
            return
        es = self.lang == "es"
        thumb = None
        lines: list[tuple[str, str, tuple]] = []
        accent = TEAL
        if hover_pt is not None:
            _sx, _sy, loc_id, name, _checked, category, state, missing = hover_pt
            accent = {"accessible": "#51cf66", "blocked": "#ff6b6b", "done": "#6c757d"}.get(state, TEAL)
            st_txt = {
                "done": tr("state_done", self.lang),
                "accessible": tr("state_accessible", self.lang),
                "blocked": tr("state_blocked", self.lang),
            }.get(state, "")
            t_hit = self.map_icons.lookup_treasure(name)
            if t_hit is not None:
                code, info = t_hit
                thumb = self.map_icons.get_tk(("ota_thumb", bool(romfs_path), code), lambda: self.map_icons.get_treasure_pil(romfs_path, code, 42))
                display = (info.get("name_es") if es else info.get("name_en")) or name
                wt = info.get("weight")
                sp = info.get("sparklium")
                lines.append((display, "#edf3f8", ("Segoe UI", 9, "bold")))
                meta = f"{category} · {st_txt}"
                if wt is not None or sp is not None:
                    meta += f" · ⚖ {wt if wt is not None else '?'} · ✦ {sp if sp is not None else '?'}"
                lines.append((meta, accent, ("Segoe UI", 8, "bold")))
            else:
                if "Defeat encounter" in name:
                    thumb = self.map_icons.get_tk(("gensei_thumb", bool(romfs_path), "CHAPPY"), lambda: self.map_icons.get_enemy_pil(romfs_path, "CHAPPY", 42))
                lines.append((name, "#edf3f8", ("Segoe UI", 9, "bold")))
                lines.append((f"{category} · {st_txt}", accent, ("Segoe UI", 8, "bold")))
            coord_info = self.marker_coords.get(loc_id)
            notes = describe_location_notes(name, coord_info[3] if coord_info else "", lang=self.lang)
            if notes:
                lines.append((notes, "#8ea2b8", ("Segoe UI", 8)))
            if missing:
                prefix = tr("missing_prefix", self.lang)
                lines.append((f"{prefix}: {', '.join(missing[:4])}", "#ffa8a8", ("Segoe UI", 8, "bold")))
        else:
            title = self._format_landmark(lm)
            lines.append((title, "#edf3f8", ("Segoe UI", 9, "bold")))
            kind = lm["kind"]
            sub = lm["subtype"]
            if kind == "onion":
                thumb = self.map_icons.onion_tk(romfs_path, sub, size=38, framed=True)
            elif kind == "cave":
                thumb = self.map_icons.cave_tk(sub, TEAL, size=34)
                accent = {"blue": "#339af0", "gray": "#adb5bd", "orange": "#ff922b"}.get(sub, TEAL)
            elif kind == "gate":
                thumb = self.map_icons.gate_tk(sub, size=32)
                accent = "#ffd43b"
            elif kind in ("bridge", "wall", "drain", "poison", "pot", "bag", "material", "jelly", "geyser"):
                thumb = self.map_icons.prop_tk(kind, size=32)
            lines.append(("Elemento del mapa (RomFS)" if es else "Map landmark (RomFS)", "#8ea2b8", ("Segoe UI", 8)))

        self._hover_thumb = thumb
        pad_x, pad_y = 10, 8
        ico_w = 50 if thumb is not None else 0
        max_len = max((len(t) for t, _, _ in lines), default=12)
        card_w = min(max(190, ico_w + max_len * 6 + pad_x * 2 + 8), max(190, cw - 20))
        card_h = max(pad_y * 2 + len(lines) * 16 + 4, 58 if thumb is not None else 42)
        hx, hy = self._map_hover_xy
        x0 = hx + 16
        y0 = hy + 16
        if x0 + card_w > cw - 8:
            x0 = hx - card_w - 14
        if y0 + card_h > ch - 8:
            y0 = hy - card_h - 14
        x0 = max(6, min(cw - card_w - 6, x0))
        y0 = max(6, min(ch - card_h - 6, y0))
        canvas.create_rectangle(x0 + 2, y0 + 3, x0 + card_w + 2, y0 + card_h + 3, fill="#070b10", outline="")
        canvas.create_rectangle(x0, y0, x0 + card_w, y0 + card_h, fill="#111a24", outline=accent, width=1)
        canvas.create_rectangle(x0, y0, x0 + 3, y0 + card_h, fill=accent, outline="")
        tx = x0 + pad_x + 2
        if thumb is not None:
            canvas.create_image(x0 + 28, y0 + card_h / 2, image=thumb)
            tx = x0 + 54
        ty = y0 + pad_y
        wrap_chars = max(18, (card_w - (tx - x0) - 10) // 6)
        for text, col, font in lines:
            shown = text if len(text) <= wrap_chars else (text[:wrap_chars - 1] + "…")
            canvas.create_text(tx, ty, text=shown, fill=col, font=font, anchor="nw")
            ty += 16

    def _on_map_leave(self, _event):
        if self._map_hover_id is not None or self._map_hover_lm is not None:
            self._map_hover_id = None
            self._map_hover_lm = None
            self.render_map()

    def _on_map_motion(self, event):
        hit = self._hit_test_map(event)
        new_hover = hit[0] if hit else None
        new_lm = None
        if hit:
            self.map_status.set(self._format_map_point(hit))
        else:
            new_lm = self._hit_test_landmark(event)
            if new_lm:
                self.map_status.set(self._format_landmark(new_lm))
        self._map_hover_xy = (event.x, event.y)
        changed = (new_hover != self._map_hover_id) or (new_lm is not self._map_hover_lm)
        self._map_hover_id = new_hover
        self._map_hover_lm = new_lm
        if changed or new_hover is not None or new_lm is not None:
            self.render_map()

    def _on_map_press(self, event):
        self.map_view["drag"] = (event.x, event.y, False)

    def _on_map_drag(self, event):
        drag = self.map_view.get("drag")
        if not drag:
            return
        dx = event.x - drag[0]
        dy = event.y - drag[1]
        moved = drag[2] or abs(dx) > 3 or abs(dy) > 3
        self.map_view["offset_x"] += dx
        self.map_view["offset_y"] += dy
        self.map_view["drag"] = (event.x, event.y, moved)
        self.render_map()

    def _on_map_release(self, event):
        drag = self.map_view.get("drag")
        self.map_view["drag"] = None
        if drag and drag[2]:
            return
        hit = self._hit_test_map(event)
        if hit:
            self._map_selected_id = hit[0]
            iid = str(hit[0])
            if self.locations.exists(iid):
                self.locations.selection_set(iid)
                self.locations.see(iid)
            self.map_status.set(self._format_map_point(hit, prefix=tr("selected_prefix", self.lang)))
            self.render_map()

    def _on_map_zoom(self, event):
        factor = 1.2 if event.delta > 0 else 1 / 1.2
        old_scale = self.map_view["scale"]
        new_scale = max(0.005, min(20.0, old_scale * factor))
        ratio = new_scale / old_scale if old_scale else 1.0
        self.map_view["offset_x"] = event.x - (event.x - self.map_view["offset_x"]) * ratio
        self.map_view["offset_y"] = event.y - (event.y - self.map_view["offset_y"]) * ratio
        self.map_view["scale"] = new_scale
        self.map_view["auto"] = False
        self.render_map()

    def send_selected_location(self):
        bridge = getattr(self, "active_bridge", None)
        selected = self.locations.selection()
        session = self.tracker_data.get("session")
        if not bridge or not selected or not isinstance(session, dict):
            self._set_status(tr("status_need_connect_select", self.lang), WARN)
            return
        location_id = int(selected[0])
        rows = {r["id"]: r for r in self.tracker_data.get("locations", [])}
        if location_id not in rows or rows[location_id].get("checked"):
            return
        path = bridge / "manual-checks.json"
        previous = read_json(path)
        ids = set(previous.get("checked_locations", [])) if previous.get("session") == session else set()
        ids.add(location_id)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=bridge, delete=False) as stream:
                temporary = Path(stream.name)
                json.dump({"schema_version": 1, "session": session, "checked_locations": sorted(ids),
                           "goal": False}, stream)
            os.replace(temporary, path)
            self._set_status(tr("status_check_sent", self.lang), OK)
        except OSError as exc:
            messagebox.showerror(tr("dlg_location_title", self.lang), str(exc))
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)

    def collect(self):
        config = dict(self.config)
        config.update({key: var.get() for key, var in self.values.items()})
        for key, required in (("flarlic_logic", config.get("goal") == "expand_field"),
                              ("rescue_logic", config.get("include_night", False))):
            if required:
                self.variable(key, True).set(True)
                config[key] = True
        onion_mode = config.get("randomize_onions", "all_except_red")
        if onion_mode not in ("all", "all_except_red", "local"):
            onion_mode = "all_except_red"
        config["randomize_onions"] = onion_mode
        config["onion_logic"] = onion_mode != "local"
        config["randomize_red_onion"] = onion_mode == "all"
        self.variable("onion_logic", True).set(config["onion_logic"])
        self.variable("randomize_red_onion", True).set(config["randomize_red_onion"])
        config["story_components"] = True
        config["story_logic"] = any(config.get(key, False) for key in
            ("onion_logic", "flarlic_logic", "rescue_logic", "oatchi_logic", "include_night", "surface_treasures"))
        config["auto_checks"] = True
        config["dandori_preset"] = True
        config["treasure_goal_percentage"] = int(config["treasure_goal_percentage"])
        config["area_goal_percentage"] = int(config["area_goal_percentage"])
        if not 10 <= config["treasure_goal_percentage"] <= 100 or not 10 <= config["area_goal_percentage"] <= 100:
            raise ValueError(tr("dlg_pct_range", self.lang))
        if not config["name"].strip() or not config["server"].strip():
            raise ValueError(tr("dlg_need_name_server", self.lang))
        config["dandori_yaml"] = {}
        if config.get("dandori_preset"):
            config["dandori_yaml"] = yaml_options(self.randomizer_editor.collect())
        return config

    def save(self):
        try:
            self.config = self.collect()
            self.randomizer_editor.save_preset()
            saved = read_json(CONFIG)
            for key in ("local_multidata", "seed_signature"):
                if key in saved:
                    self.config[key] = saved[key]
            CONFIG.write_text(json.dumps(self.config, ensure_ascii=False, indent=2), encoding="utf-8")
            self._set_status(tr("status_saved", self.lang), OK)
            return True
        except (ValueError, OSError) as exc:
            messagebox.showerror(tr("dlg_config_title", self.lang), str(exc))
            return False

    def export_yaml(self):
        try:
            config = self.collect()
            slot_slug = re.sub(r"[^A-Za-z0-9_-]", "", str(config.get("name", "")).strip())[:32] or "Pikmin4"
            path = filedialog.asksaveasfilename(defaultextension=".yaml",
                filetypes=(("YAML", "*.yaml"), (tr("dlg_all_files", self.lang), "*.*")),
                initialfile=f"{slot_slug}.yaml")
            if not path:
                return
            keys = ("area_scope", "goal", "treasure_goal_percentage", "area_goal_percentage", "creature_activity",
                    "area_sparklium_requirement", "area_order", "randomizer", "area_unlocks", "include_caves",
                    "individual_cave_keys", "dandori_cave_keys", "story_logic", "story_components", "randomize_onions", "onion_logic",
                    "randomize_red_onion", "flarlic_logic", "rescue_logic", "oatchi_logic", "include_night",
                    "surface_treasures", "include_olimar", "include_command_post", "creaturesanity",
                    "encounter_checks", "exploration_checks", "wild_pikmin_checks", "breakable_checks",
                    "mechanism_checks", "discovery_checks", "sparklium_checks", "auto_checks", "pass_placement", "key_placement",
                    "story_placement", "token_placement")
            from tools.ap_patch import expected_world_version
            lines = [f'name: {json.dumps(config["name"], ensure_ascii=False)}', 'game: "Pikmin 4"', 'Pikmin 4:']
            lines.append(f"  world_version: {json.dumps(expected_world_version(), ensure_ascii=False)}")
            lines.extend(f"  {key}: {json.dumps(config[key], ensure_ascii=False)}" for key in keys if key in config)
            lines.extend(f"  {key}: {json.dumps(value, ensure_ascii=False)}"
                         for key, value in config.get("dandori_yaml", {}).items())
            Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
            messagebox.showinfo(tr("dlg_yaml_title", self.lang), tr("dlg_yaml_done", self.lang))
        except (OSError, ValueError, KeyError) as exc:
            messagebox.showerror(tr("dlg_yaml_title", self.lang), str(exc))

    def open_appikmin4(self):
        if self.process and self.process.poll() is None:
            messagebox.showinfo(tr("dlg_patch_title", self.lang), tr("dlg_stop_before_patch", self.lang))
            return
        romfs = self.variable("romfs").get().strip()
        if not romfs or not Path(romfs).is_dir():
            messagebox.showerror(tr("dlg_patch_title", self.lang), tr("dlg_need_romfs", self.lang))
            self.tabs.select(4)
            return
        path = filedialog.askopenfilename(
            title=tr("dlg_select_patch", self.lang),
            filetypes=(("Pikmin 4 AP", "*.appikmin4"), ("JSON", "*.json"), (tr("dlg_all_files", self.lang), "*.*")),
        )
        if not path:
            return
        try:
            meta = read_appikmin4_meta(path)
            actual_ver = read_appikmin4_version(path)
        except (OSError, ValueError, zipfile.BadZipFile) as exc:
            messagebox.showerror(tr("dlg_patch_title", self.lang), tr("dlg_patch_read_err", self.lang, err=exc))
            return

        from tools.ap_patch import expected_world_version
        expected_ver = expected_world_version()
        if expected_ver and actual_ver != expected_ver:
            a_sem = _parse_semver(actual_ver)
            e_sem = _parse_semver(expected_ver)
            if a_sem and e_sem and a_sem < e_sem:
                if messagebox.askyesno(
                    tr("dlg_patch_title", self.lang),
                    tr("dlg_patch_ver_old", self.lang, actual=actual_ver or "?", expected=expected_ver),
                ):
                    self.download_latest_apworld()
            elif a_sem and e_sem and a_sem > e_sem:
                messagebox.showerror(
                    tr("dlg_patch_title", self.lang),
                    tr("dlg_patch_ver_new", self.lang, actual=actual_ver, expected=expected_ver),
                )
            else:
                messagebox.showerror(
                    tr("dlg_patch_title", self.lang),
                    tr("dlg_patch_ver_mismatch", self.lang, actual=actual_ver or "?", expected=expected_ver),
                )
            return

        detected = []
        if meta["server"]:
            detected.append(tr("meta_server", self.lang, val=meta["server"]))
        if meta["slot_name"]:
            detected.append(tr("meta_slot", self.lang, val=meta["slot_name"]))
        if meta["seed"]:
            detected.append(tr("meta_seed", self.lang, val=meta["seed"]))

        slug_seed = re.sub(r"[^A-Za-z0-9_-]", "", meta["seed"])[:16] or "patch"
        slug_slot = re.sub(r"[^A-Za-z0-9_-]", "", meta["slot_name"])[:24] or "player"
        out_dir = str(ROOT / "build" / "patches" / f"{slug_seed}-{slug_slot}")

        if detected:
            summary_lines = "\n".join(detected)
            note = tr("dlg_patch_note_server", self.lang) if meta["server"] else tr("dlg_patch_note_no_server", self.lang)
            if not messagebox.askyesno(
                tr("dlg_load_patch_title", self.lang),
                tr("dlg_patch_confirm", self.lang, lines=summary_lines, slug=f"{slug_seed}-{slug_slot}", note=note),
            ):
                return
            if meta["server"]:
                self.variable("server").set(meta["server"])
            if meta["slot_name"]:
                self.variable("name").set(meta["slot_name"])
            summary_text = " · ".join(detected)
            self.config["last_patch_summary"] = summary_text
            self.last_patch_info.set(summary_text)
            if meta["server"] or meta["slot_name"]:
                self.save()
        else:
            out_dir = filedialog.askdirectory(
                title=tr("dlg_patch_out_title", self.lang),
                initialdir=str(ROOT / "build" / "patches"),
            )
            if not out_dir:
                return

        frozen = getattr(sys, "frozen", False)
        python = self.variable("python").get().strip()
        if not frozen and (not python or not Path(python).is_file()):
            python = sys.executable
        self._set_status(tr("status_patch_building", self.lang), WARN)
        self.tabs.select(5)
        self.events.put(tr("log_patch_start", self.lang, src=path, dst=out_dir))

        def worker():
            try:
                if frozen:
                    from tools.ap_patch import build_from_appikmin4
                    old_lang = os.environ.get("P4AP_LANG")
                    os.environ["P4AP_LANG"] = self.lang
                    try:
                        summary = build_from_appikmin4(Path(path), Path(romfs), Path(out_dir))
                        self.events.put(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
                        code = 0
                    except (OSError, ValueError, zipfile.BadZipFile) as exc:
                        self.events.put(f"[.appikmin4] Error: {exc}\n")
                        code = 1
                    finally:
                        if old_lang is None:
                            os.environ.pop("P4AP_LANG", None)
                        else:
                            os.environ["P4AP_LANG"] = old_lang
                else:
                    env = os.environ.copy()
                    env["P4AP_LANG"] = self.lang
                    proc = subprocess.Popen(
                        [python, "-u", str(ROOT / "tools" / "ap_patch.py"),
                         path, "--romfs", romfs, "--output", out_dir],
                        cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True, encoding="utf-8", errors="replace", **self.hidden(),
                    )
                    for line in proc.stdout:
                        self.events.put(line)
                    code = proc.wait()
                if code == 0:
                    self.events.put(tr("log_patch_ok", self.lang))
                    ready_msg = (
                        tr("dlg_patch_done_room", self.lang, out=out_dir, server=meta["server"],
                           slot=meta["slot_name"] or tr("dlg_patch_no_slot", self.lang))
                        if meta["server"]
                        else tr("dlg_patch_done", self.lang, out=out_dir)
                    )
                    self.root.after(0, lambda m=ready_msg: (
                        self._set_status(tr("status_patch_ready", self.lang), OK),
                        self.refresh_games(),
                        messagebox.showinfo(tr("dlg_patch_title", self.lang), m),
                    ))
                else:
                    self.events.put(tr("log_patch_err", self.lang, code=code))
                    self.root.after(0, lambda c=code: (
                        self._set_status(tr("status_patch_err_code", self.lang, code=c), ERR),
                        messagebox.showerror(tr("dlg_patch_title", self.lang), tr("dlg_patch_build_err", self.lang, code=c)),
                    ))
            except OSError as exc:
                self.events.put(f"[.appikmin4] Error: {exc}\n")
                self.root.after(0, lambda e=exc: (
                    self._set_status(tr("status_patch_err", self.lang), ERR),
                    messagebox.showerror(tr("dlg_patch_title", self.lang), str(e)),
                ))

        threading.Thread(target=worker, daemon=True).start()

    def install(self, silent=False):
        try:
            if getattr(sys, "frozen", False) or not (ROOT / "tools/build_world.py").is_file():
                if silent:
                    return True
                self.download_latest_apworld()
                return True
            ap = Path(self.variable("ap_root").get())
            if not (ap / "CommonClient.py").is_file():
                raise ValueError(tr("dlg_apworld_need_ap", self.lang))
            destination = ap / "custom_worlds/pikmin4.apworld"
            python = self.variable("python").get()
            if not Path(python).is_file():
                raise ValueError(tr("dlg_apworld_need_py", self.lang))
            subprocess.run([python, str(ROOT / "tools/build_world.py")], check=True,
                           capture_output=True, **self.hidden())
            source = ROOT / "dist/pikmin4.apworld"
            if destination.exists() and destination.read_bytes() == source.read_bytes():
                if not silent:
                    messagebox.showinfo(tr("dlg_apworld_title", self.lang), tr("dlg_apworld_uptodate", self.lang))
                return True
            if destination.exists() and not messagebox.askyesno(tr("dlg_apworld_title", self.lang), tr("dlg_apworld_replace", self.lang)):
                return False
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            if not silent:
                messagebox.showinfo(tr("dlg_apworld_title", self.lang), tr("dlg_apworld_installed", self.lang))
            return True
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            messagebox.showerror(tr("dlg_apworld_title", self.lang), str(exc))
            return False

    @staticmethod
    def hidden():
        return {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}

    def start(self, new_seed):
        if self.process and self.process.poll() is None:
            return
        address = self.variable("server").get().strip()
        if address == "local" or "/room/" in address or address.startswith(("https://", "http://")):
            messagebox.showerror(tr("dlg_server_title", self.lang), tr("dlg_server_example", self.lang))
            return
        if ":" not in address:
            messagebox.showerror(tr("dlg_server_title", self.lang), tr("dlg_server_port", self.lang))
            return
        if new_seed and self.variable("server").get() != "local":
            messagebox.showerror(tr("dlg_game_title", self.lang), tr("dlg_local_only", self.lang))
            return
        if new_seed and not messagebox.askyesno(tr("dlg_new_seed_title", self.lang), tr("dlg_new_seed_confirm", self.lang)):
            return
        if not self.save():
            return
        for key in ("game", "exefs", "romfs"):
            raw = str(self.config.get(key, "")).strip()
            if not raw or not Path(raw).exists():
                messagebox.showerror(tr("nav_settings", self.lang), tr("dlg_path_missing", self.lang, key=key))
                self.tabs.select(4)
                return
        try:
            from tools.build_pluckomp_ap import is_recomp_outdated
            outdated, reason = is_recomp_outdated(Path(self.config["game"]), RESOURCES / "native")
        except Exception:
            outdated, reason = False, "ok"
        if outdated and reason in ("missing_stamp", "hash_mismatch"):
            if self.lang == "es":
                title = "Recompilación desactualizada"
                body = ("Tu pluckomp-ap.exe está desactualizado o se compiló antes del detector de versiones.\n\n"
                        "Pulsa 'Prepare Pluckomp AP' en Ajustes para recompilarlo con los últimos fixes.\n\n"
                        "¿Quieres iniciar igualmente con la versión actual?")
            else:
                title = "Outdated Recomp Build"
                body = ("Your pluckomp-ap.exe is outdated or was built before update detection.\n\n"
                        "Click 'Prepare Pluckomp AP' in Settings to rebuild with the latest fixes.\n\n"
                        "Do you want to launch anyway with the current build?")
            if not messagebox.askyesno(title, body):
                self.tabs.select(4)
                return
        ap_root = str(self.config.get("ap_root", "")).strip()
        if ap_root and (Path(ap_root) / "CommonClient.py").is_file():
            self.install(silent=True)
        if (not new_seed and self.config["server"] == "local" and self.config.get("local_multidata")
                and Path(self.config["local_multidata"]).is_file()
                and self.config.get("seed_signature") != seed_signature(self.config)):
            if not messagebox.askyesno(tr("dlg_opts_changed_title", self.lang), tr("dlg_opts_changed_confirm", self.lang)):
                return
            new_seed = True
        self.runtime = Path(tempfile.mkdtemp(prefix="p4ap-gui-"))
        env = os.environ.copy()
        env["P4AP_LAUNCHER_STATE"] = str(self.runtime / "state.json")
        env["P4AP_LAUNCHER_STOP"] = str(self.runtime / "stop")
        env["PYTHONIOENCODING"] = "utf-8"
        if getattr(self, "selected_profile", None):
            env["P4AP_SELECTED_PROFILE"] = self.selected_profile
        if self.password.get():
            env["P4AP_SERVER_PASSWORD"] = self.password.get()
        python_cfg = str(self.config.get("python", "")).strip()
        python = Path(python_cfg) if (python_cfg and Path(python_cfg).is_file()) else Path(sys.executable)
        if getattr(sys, "frozen", False):
            def _run_frozen():
                from tools.launch import launch as run_launch
                old_env = os.environ.copy()
                try:
                    os.environ.update(env)
                    run_launch(dict(self.config), new_seed)
                except SystemExit as exc:
                    self.events.put(f"[Session] {exc}\n")
                except Exception as exc:
                    self.events.put(f"[Session Error] {exc}\n")
                finally:
                    for k in ("P4AP_LAUNCHER_STATE", "P4AP_LAUNCHER_STOP", "P4AP_SELECTED_PROFILE", "P4AP_SERVER_PASSWORD"):
                        if k in old_env:
                            os.environ[k] = old_env[k]
                        else:
                            os.environ.pop(k, None)
                    try:
                        (self.runtime / "state.json").write_text(json.dumps({"phase": "stopped", "bridge": None}), encoding="utf-8")
                    except OSError:
                        pass

            class _ThreadProc:
                def __init__(self, thread):
                    self._t = thread
                def poll(self):
                    return None if self._t.is_alive() else 0
                def terminate(self):
                    pass

            th = threading.Thread(target=_run_frozen, daemon=True)
            th.start()
            self.process = _ThreadProc(th)
        else:
            command = [str(python), "-u", str(ROOT / "tools/launch.py")]
            if new_seed:
                command.append("--new-seed")
            try:
                self.process = subprocess.Popen(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                                text=True, encoding="utf-8", errors="replace", **self.hidden())
            except OSError as exc:
                messagebox.showerror("Start", str(exc))
                return
            threading.Thread(target=self.read_logs, args=(self.process,), daemon=True).start()
        self.tracker_data = {}
        self.marker_coords = self._load_marker_coords(self.lang)
        self.radar_maps = RadarMapProvider(ROOT / "build" / "tracker-maps")
        self.map_icons = MapIconLibrary(
            self.radar_maps,
            ROOT / "build" / "tracker-maps",
            RESOURCES / "worlds" / "pikmin4" / "real_treasures.json",
        )
        self._radar_photo = None
        self._radar_photo_key = None
        self.map_view = {"scale": 1.0, "offset_x": 0.0, "offset_y": 0.0, "drag": None, "auto": True}
        self._map_points = []
        self._map_landmarks = []
        self._map_selected_id = None
        self._map_hover_id = None
        self._map_hover_lm = None
        self._map_hover_xy = (0, 0)
        self._hover_thumb = None
        self._map_visible = []
        self._last_level_sig = None
        self._last_followed_level = ""
        self._player_pos = None
        self._last_pos_sig = None
        self.last_rows = None
        self.render_tracker()
        self._set_status(tr("status_preparing", self.lang), WARN)
        self.start_button.configure(state="disabled")
        self.new_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.tabs.select(self.tracker)

    def read_logs(self, process):
        for line in process.stdout:
            self.events.put(line)
        process.stdout.close()

    def stop(self):
        if self.process and self.process.poll() is None and messagebox.askyesno(
                tr("dlg_stop_title", self.lang), tr("dlg_stop_confirm", self.lang)):
            (self.runtime / "stop").touch()
            self._set_status(tr("status_closing", self.lang), WARN)

    def poll(self):
        pending_update = getattr(self, "_pending_launcher_update", None)
        if pending_update is not None:
            self._pending_launcher_update = None
            self._apply_launcher_update_banner(pending_update)
        self.active_bridge = None
        while True:
            try:
                line = self.events.get_nowait()
            except queue.Empty:
                break
            tag = None
            low = line.casefold()
            if "error" in low or "traceback" in low or "exception" in low:
                tag = "error"
            elif line.startswith("[.appikmin4]"):
                tag = "info"
            elif "correctamente" in low or "successfully" in low or "ok" in low:
                tag = "ok"
            self.log_text.configure(state="normal")
            if tag:
                self.log_text.insert("end", line, tag)
            else:
                self.log_text.insert("end", line)
            self.log_text.see("end")
            self.log_text.configure(state="disabled")
        if self.process:
            if self.process.poll() is not None:
                code = self.process.returncode
                self._set_status(tr("status_finished", self.lang, code=code), ERR if code else FG_DIM)
                if code:
                    self.tabs.select(self.logs)
                self.start_button.configure(state="normal")
                self.new_button.configure(state="normal")
                self.stop_button.configure(state="disabled")
                self.config.update(read_json(CONFIG))
                self.process = None
            else:
                state = read_json(self.runtime / "state.json")
                phase = state.get("phase")
                if not (self.runtime / "stop").exists():
                    self._set_status({
                        "preparing": tr("status_preparing", self.lang),
                        "connecting": tr("status_connecting", self.lang),
                        "playing": tr("status_playing", self.lang),
                        "stopped": tr("status_closing", self.lang),
                    }.get(phase, tr("status_preparing", self.lang)))
                if state.get("bridge"):
                    bridge = Path(state["bridge"])
                    status = read_json(bridge / "tracker-status.json")
                    if status.get("connected"):
                        self.active_bridge = bridge
                        data = read_json(bridge / "tracker.json")
                        if data != self.tracker_data:
                            self.tracker_data = data
                            areas = sorted({r["name"].split(" - ", 1)[0] for r in data.get("locations", [])})
                            self.area_box.configure(values=(self._all_areas_label, *areas))
                            if self.area.get() not in areas:
                                self.area.set(self._all_areas_label)
                        self.render_tracker()
                        self._poll_current_level(bridge)
                        self._poll_player_pos(bridge)
                    elif phase == "playing" and not (self.runtime / "stop").exists():
                        self._set_status(tr("status_disconnected", self.lang), ERR)
        else:
            sb_bridge = Path(os.environ.get("P4AP_SANDBOX_BRIDGE") or (ROOT / "build" / "profiles" / "sandbox-test" / "bridge"))
            if (sb_bridge / "current-level.native").is_file():
                self._poll_current_level(sb_bridge)
            if (sb_bridge / "player-pos.native").is_file():
                self._poll_player_pos(sb_bridge)
        self.root.after(500, self.poll)

    def _poll_player_pos(self, bridge: Path):
        path = bridge / "player-pos.native"
        try:
            st = path.stat()
        except OSError:
            return
        sig = (st.st_mtime_ns, st.st_size)
        if sig == self._last_pos_sig:
            return
        self._last_pos_sig = sig
        try:
            parsed = parse_player_pos(path.read_text(encoding="utf-8", errors="ignore"))
        except OSError:
            return
        if parsed is None:
            return
        self._player_pos = parsed
        if hasattr(self, "map_canvas"):
            self.render_map()

    def _poll_current_level(self, bridge: Path):
        if not hasattr(self, "map_autofollow") or not self.map_autofollow.get():
            return
        path = bridge / "current-level.native"
        try:
            st = path.stat()
        except OSError:
            return
        sig = (st.st_mtime_ns, st.st_size)
        if sig == self._last_level_sig:
            return
        self._last_level_sig = sig
        try:
            level = parse_current_level(path.read_text(encoding="utf-8", errors="ignore"))
        except OSError:
            return
        if not level or level == self._last_followed_level:
            return
        self._last_followed_level = level
        choices = list(self.map_box["values"]) if hasattr(self, "map_box") else []
        match = match_map_for_level(level, choices)
        if match and match != self.map_choice.get():
            self.map_view["auto"] = True
            self.map_choice.set(match)

    def close(self):
        if self.process and self.process.poll() is None:
            if not (self.runtime / "stop").exists():
                self.stop()
            if (self.runtime / "stop").exists():
                self.root.after(500, self.close)
            return
        self.root.destroy()


def main():
    root = tk.Tk()
    app = Launcher(root)
    test_path = os.environ.get("P4AP_GUI_SELFTEST")
    if test_path:
        root.withdraw()
        for index in range(6):
            app.tabs.select(index)
            root.update_idletasks()
        app.tracker_data = {"session": {"seed": "test", "team": 0, "slot": 1},
                            "locations": [{"id": 1, "name": "Test - Location", "checked": False}],
                            "inventory": [{"id": 1, "name": "Flarlic", "count": 2}],
                            "goal": {"type": "expand_field", "item_id": 1, "required": 8}}
        app.render_tracker()
        assert len(app.locations.get_children()) == 1 and "2/8" in app.summary.get()
        app.category.set(app._cat_labels["Tesoros"])
        assert len(app.locations.get_children()) == 0
        app.category.set(app._all_cats_label)
        assert len(app.locations.get_children()) == 1
        with tempfile.TemporaryDirectory() as folder:
            app.active_bridge = Path(folder)
            app.locations.selection_set("1")
            app.send_selected_location()
            assert read_json(Path(folder) / "manual-checks.json")["checked_locations"] == [1]
        assert len(app.marker_coords) > 1000
        sample_id = next(iter(app.marker_coords))
        app.tracker_data = {"session": {"seed": "test", "team": 0, "slot": 1},
                            "locations": [{"id": sample_id, "name": "Area001 - Test Marker", "category": "Tesoros", "checked": False}],
                            "inventory": [],
                            "goal": {"type": "expand_field", "item_id": 1, "required": 8}}
        app.render_tracker()
        app.tracker_views.select(1)
        root.update_idletasks()
        assert app.map_choice.get() != ""
        assert len(app._map_points) == 1
        assert len(app.randomizer_editor.categories) == 9
        for cid in app.randomizer_editor.categories:
            app.randomizer_editor.select_category(cid)
            root.update_idletasks()
        from tools.dandori_preset import DEFAULTS
        assert len(app.randomizer_editor.collect()) == len(DEFAULTS)
        root.update_idletasks()
        assert len(yaml_options({})) == len(DEFAULTS) + 1
        Path(test_path).write_text(json.dumps({"ok": True, "lang": app.lang, "root": str(ROOT),
                                              "icon": app.logo is not None}), encoding="utf-8")
        root.destroy()
        return
    root.mainloop()


if __name__ == "__main__":
    main()
