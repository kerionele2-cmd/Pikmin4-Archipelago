"""Modern botanical studio Option Creator for Pikmin 4 Archipelago (EN / ES)."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from tools.dandori_dialog import AP_FIELDS
from tools.dandori_preset import DEFAULTS, GROUPS, validate
from tools.dandori_rules import CREATURE_NAMES, availability, prepare_settings
from tools.i18n_options import CATEGORIES, ap_meta, dandori_meta, disabled_reason, ot, qol_meta

# Palette matching the main launcher
BG_RAIL = "#0e141b"
BG_MAIN = "#131b24"
BG_CARD = "#192431"
BG_ROW_ALT = "#1d2938"
BG_INPUT = "#121a24"
BG_BORDER = "#253547"
BG_HOVER = "#233447"
BG_ACTIVE = "#1d3328"
ACCENT = "#a7e05a"
ACCENT_DARK = "#102014"
TEAL = "#5ec4b6"
WARN = "#f2c14e"
WARN_BG = "#2b2517"
WARN_BORDER = "#5e4c21"
FG = "#edf3f8"
FG_MUTED = "#8ea2b8"
FG_DIM = "#5d738a"

AP_SAFE_OVERRIDES = {
    "randCreatures": True, "randEnemyDrops": False, "allCreaturesDrop": False,
    "randGenerateNums": False, "randBossGenerateNums": False,
    "retainSpawners": True, "retainNonBosses": True, "retainBosses": True,
    "allBosses": False, "retainWildPikmin": True, "bossesCanDrop": False,
    "noOverworldSnowfake": True, "asInfiniteChance": 0, "randIntFunction": "lowWeighted",
    "randPortals": False, "randDisabled": False, "forceCaves": False,
    "excludeGates": True, "gatesDrop": False, "randStartingOnion": False,
    "randAllOnions": False, "startingFlarlics": 0, "randTreasures": False,
    "randObjects": False, "randMaterialPiles": 0,
}

CHAOS_OVERRIDES = {
    **AP_SAFE_OVERRIDES,
    "randCreatures": True, "randEnemyDrops": True, "allCreaturesDrop": True,
    "creatureDropChance": 100, "randGenerateNums": True, "randGenerateNumLimit": 3,
    "randBossGenerateNums": False, "retainNonBosses": False, "retainBosses": True,
    "bossesCanDrop": True, "bossDropChance": 15, "asInfiniteChance": 15,
    "randIntFunction": "lowWeighted", "randTreasures": True,
}

VANILLA_OVERRIDES = {
    **AP_SAFE_OVERRIDES,
    "randCreatures": False, "randEnemyDrops": False, "allCreaturesDrop": False,
    "randTreasures": False, "randObjects": False, "randPortals": False,
    "randomiseNight": False,
}

# Category -> ordered list of ("ap" | "dandori", key)
CATEGORY_ITEMS: dict[str, tuple[tuple[str, str], ...]] = {
    "goal": (
        ("ap", "goal"),
        ("ap", "treasure_goal_percentage"),
        ("ap", "area_goal_percentage"),
        ("ap", "creature_activity"),
    ),
    "areas": (
        ("ap", "area_scope"),
        ("ap", "area_unlocks"),
        ("ap", "area_sparklium_requirement"),
        ("ap", "area_order"),
        ("ap", "include_caves"),
        ("ap", "individual_cave_keys"),
        ("ap", "dandori_cave_keys"),
        ("ap", "include_olimar"),
        ("ap", "include_command_post"),
        ("ap", "include_night"),
    ),
    "pikmin": (
        ("ap", "randomize_onions"),
        ("ap", "flarlic_logic"),
        ("ap", "rescue_logic"),
        ("ap", "oatchi_logic"),
        ("ap", "surface_treasures"),
    ),
    "checks": (
        ("ap", "creaturesanity"),
        ("ap", "exploration_checks"),
        ("ap", "wild_pikmin_checks"),
        ("ap", "encounter_checks"),
        ("ap", "breakable_checks"),
        ("ap", "mechanism_checks"),
        ("ap", "discovery_checks"),
        ("ap", "sparklium_checks"),
    ),
    "placement": (
        ("ap", "pass_placement"),
        ("ap", "key_placement"),
        ("ap", "story_placement"),
        ("ap", "token_placement"),
        ("ap", "randomizer"),
    ),
    "qol": (
        ("qol", "qol_fast_seeds"),
        ("qol", "qol_oatchi_carry_speed"),
        ("qol", "qol_no_creature_sparklium"),
        ("qol", "qol_skip_tutorials"),
        ("qol", "qol_skip_cutscenes"),
        ("qol", "qol_skip_chatter"),
        ("qol", "qol_skip_first_day"),
    ),
    "dandori_creatures": tuple(("dandori", entry[0]) for entry in GROUPS["Creatures"]),
    "dandori_objects": (
        ("dandori", "randTreasures"),
        ("dandori", "randPortals"),
        ("dandori", "randOverworldOnly"),
        ("dandori", "randDisabled"),
        ("dandori", "retainExits"),
        ("dandori", "randObjects"),
        ("dandori", "forceCaves"),
        ("dandori", "objectsLfL"),
        ("dandori", "hazardsLfL"),
        ("dandori", "excludeGates"),
        ("dandori", "gatesDrop"),
        ("dandori", "randObjectDrops"),
        ("dandori", "allObjectsDrop"),
        ("dandori", "objectDropChance"),
        ("dandori", "objectsKeepGenerateNum"),
        ("dandori", "randMaterialPiles"),
        ("dandori", "randStartingOnion"),
        ("dandori", "randAllOnions"),
        ("dandori", "retainOSTOnions"),
        ("dandori", "startingFlarlics"),
    ),
    "dandori_stats": tuple(("dandori", entry[0]) for entry in GROUPS["General"])
    + tuple(("dandori", entry[0]) for entry in GROUPS["Stats"]),
}

LOGIC_ONLY_KEYS = {
    "include_night",
    "exploration_checks",
    "wild_pikmin_checks",
    "breakable_checks",
    "mechanism_checks",
    "discovery_checks",
}
PARTIAL_KEYS = {
    "include_caves",
    "individual_cave_keys",
    "rescue_logic",
    "creaturesanity",
    "encounter_checks",
    "include_olimar",
    "include_command_post",
    "surface_treasures",
}
NEW_KEYS = {
    "randomize_onions", "area_goal_percentage", "area_sparklium_requirement",
    "area_order", "sparklium_checks", "dandori_cave_keys",
    "qol_fast_seeds", "qol_oatchi_carry_speed", "qol_no_creature_sparklium",
    "qol_skip_tutorials", "qol_skip_cutscenes", "qol_skip_chatter",
    "qol_skip_first_day",
}
QOL_CHOICES: dict[str, tuple[str, ...] | None] = {
    "qol_fast_seeds": ("vanilla", "4x", "10x"),
    "qol_oatchi_carry_speed": ("vanilla", "2x", "4x"),
    "qol_no_creature_sparklium": None,
    "qol_skip_tutorials": None,
    "qol_skip_cutscenes": None,
    "qol_skip_chatter": None,
    "qol_skip_first_day": None,
}
DANDORI_CATEGORIES = {"dandori_creatures", "dandori_objects", "dandori_stats"}


def _int_bounds(kind: str, key: str) -> tuple[int, int, str]:
    if kind == "ap":
        return 10, 100, "%"
    if key == "randMaterialPiles":
        return -999, 999, ""
    if key == "startingFlarlics":
        return 0, 8, ""
    if key.endswith(("MultiplierMin", "MultiplierMax")):
        return 0, 200, "%"
    if key in ("creatureDropChance", "bossDropChance", "asInfiniteChance", "objectDropChance"):
        return 0, 100, "%"
    if key in ("randGenerateNumLimit", "randBossGenerateNumLimit", "asLimit", "asIntervalLimit",
               "randMaxDrops", "dropLimitMax"):
        return 1, 999, ""
    return 0, 999, ""


def _uses_slider(kind: str, key: str) -> bool:
    if kind == "ap":
        return key in ("treasure_goal_percentage", "area_goal_percentage")
    return (
        key in ("creatureDropChance", "bossDropChance", "asInfiniteChance", "objectDropChance", "startingFlarlics")
        or key.endswith(("MultiplierMin", "MultiplierMax"))
    )


class ToggleSwitch(tk.Canvas):
    """Crisp pill toggle switch drawn on Canvas."""

    def __init__(self, parent, variable: tk.BooleanVar, on_toggle=None, bg=BG_CARD):
        super().__init__(parent, width=44, height=24, bg=bg, highlightthickness=0, cursor="hand2")
        self.variable = variable
        self.on_toggle = on_toggle
        self._disabled = False
        self._trace = variable.trace_add("write", lambda *_: self.redraw())
        self.bind("<Button-1>", self._clicked)
        self.bind("<Destroy>", self._cleanup)
        self.redraw()

    def _cleanup(self, event):
        if event.widget is self and self._trace:
            try:
                self.variable.trace_remove("write", self._trace)
            except tk.TclError:
                pass
            self._trace = None

    def set_disabled(self, disabled: bool):
        self._disabled = bool(disabled)
        self.configure(cursor="arrow" if self._disabled else "hand2")
        self.redraw()

    def _clicked(self, _event=None):
        if self._disabled:
            return
        self.variable.set(not self.variable.get())
        if self.on_toggle:
            self.on_toggle()

    def redraw(self):
        self.delete("all")
        on = bool(self.variable.get())
        if self._disabled:
            track = "#1e2a38"
            border = "#283647"
            knob = "#4b5f74"
        elif on:
            track = ACCENT
            border = ACCENT
            knob = ACCENT_DARK
        else:
            track = "#263547"
            border = "#354961"
            knob = "#cddbe8"
        # Pill track
        self.create_oval(1, 2, 21, 22, fill=track, outline=border, width=1)
        self.create_oval(23, 2, 43, 22, fill=track, outline=border, width=1)
        self.create_rectangle(11, 2, 33, 22, fill=track, outline="")
        self.create_line(11, 2, 33, 2, fill=border)
        self.create_line(11, 22, 33, 22, fill=border)
        kx = 24 if on else 4
        self.create_oval(kx, 4, kx + 16, 20, fill=knob, outline="")


class RandomizerEditor(tk.Frame):
    """Ground-up Option Creator with category rail, live search, preset chips, and custom controls."""

    def __init__(self, parent, launcher, root, _help_options=None):
        super().__init__(parent, bg=BG_MAIN)
        self.launcher = launcher
        self.root = Path(root)
        self.lang = getattr(launcher, "lang", "en")
        self.categories = [c[0] for c in CATEGORIES]
        self.active_category = self.categories[0]
        self.active_preset = "balanced"
        self.settings: dict[str, tk.Variable] = {}
        self.ap_choices: dict[str, tuple | range | None] = {
            key: choices for key, _label, choices in AP_FIELDS
        }
        self.dandori_meta_map: dict[str, tuple[str, str, object, str]] = {
            key: (key, label, default, desc)
            for entries in GROUPS.values()
            for key, label, default, desc in entries
        }
        # Re-map dandori items cleanly so every key from GROUPS appears exactly once.
        assigned = {k for items in CATEGORY_ITEMS.values() for kind, k in items if kind == "dandori"}
        missing_d = set(DEFAULTS.keys()) - assigned
        if missing_d:
            CATEGORY_ITEMS["dandori_objects"] = CATEGORY_ITEMS["dandori_objects"] + tuple(
                ("dandori", k) for k in sorted(missing_d)
            )
        # Ensure Dandori categories don't duplicate
        seen_d: set[str] = set()
        for cid in ("dandori_creatures", "dandori_objects", "dandori_stats"):
            cleaned = []
            for kind, k in CATEGORY_ITEMS[cid]:
                if kind == "dandori" and k in seen_d:
                    continue
                if kind == "dandori":
                    seen_d.add(k)
                cleaned.append((kind, k))
            CATEGORY_ITEMS[cid] = tuple(cleaned)

        self.preset_path = self.root / "build/dandori-preset.json"
        try:
            preset = (
                validate(json.loads(self.preset_path.read_text(encoding="utf-8")))
                if self.preset_path.exists()
                else DEFAULTS | AP_SAFE_OVERRIDES
            )
        except (OSError, ValueError):
            preset = DEFAULTS | AP_SAFE_OVERRIDES

        for key, (_, _, default, _) in self.dandori_meta_map.items():
            if type(default) is bool:
                self.settings[key] = tk.BooleanVar(value=preset[key])
            elif type(default) is dict:
                self.settings[key] = tk.StringVar(value=json.dumps(preset[key]))
            else:
                self.settings[key] = tk.StringVar(value=str(preset[key]))

        # Live row control references for dynamic disable updates
        self._row_refs: dict[tuple[str, str], dict] = {}
        self._nav_items: dict[str, tuple[tk.Frame, tk.Frame, tk.Label, tk.Label, tk.Label]] = {}
        self._preset_btns: dict[str, tk.Label] = {}
        self._search_var = tk.StringVar(value="")
        self._match_var = tk.StringVar(value="")
        self._summary_pills: list[tk.Label] = []
        self._warn_label: tk.Label | None = None
        self._warn_box: tk.Frame | None = None
        self._refresh_pending = False

        self._build_layout()
        self._attach_traces()
        self._refresh_pending = False
        self._refreshing = False
        self._render_category()
        self.refresh_dependencies()

    # ───────────────────────── Layout ─────────────────────────
    def _build_layout(self):
        # 1. Top Studio Toolbar (2 compact rows so buttons never clip in smaller windows)
        toolbar_outer = tk.Frame(self, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1)
        toolbar_outer.pack(fill="x", pady=(0, 8))
        toolbar = tk.Frame(toolbar_outer, bg=BG_CARD, padx=12, pady=8)
        toolbar.pack(fill="x")

        row1 = tk.Frame(toolbar, bg=BG_CARD)
        row1.pack(fill="x")

        # Preset pills
        presets_frame = tk.Frame(row1, bg=BG_CARD)
        presets_frame.pack(side="left")
        for pid, pkey, action in (
            ("balanced", "preset_balanced", self.apply_ap_profile),
            ("chaos", "preset_chaos", lambda: self._pick_preset("chaos", DEFAULTS | CHAOS_OVERRIDES)),
            ("vanilla", "preset_vanilla", lambda: self._pick_preset("vanilla", DEFAULTS | VANILLA_OVERRIDES)),
            ("reset", "preset_reset", lambda: self._pick_preset("reset", dict(DEFAULTS))),
        ):
            lbl = tk.Label(
                presets_frame,
                text=ot(pkey, self.lang),
                bg=BG_INPUT,
                fg=FG_MUTED,
                font=("Segoe UI", 8, "bold"),
                padx=10,
                pady=5,
                cursor="hand2",
                highlightbackground=BG_BORDER,
                highlightthickness=1,
            )
            lbl.pack(side="left", padx=(0, 5))
            lbl.bind("<Button-1>", lambda _e, fn=action: fn())
            self._preset_btns[pid] = lbl
        self._style_preset_pills()

        # Search input
        search_wrap = tk.Frame(row1, bg=BG_INPUT, highlightbackground=BG_BORDER, highlightthickness=1)
        search_wrap.pack(side="left", padx=(12, 0), fill="x", expand=True)
        tk.Label(search_wrap, text="⌕", bg=BG_INPUT, fg=FG_DIM, font=("Segoe UI", 10)).pack(side="left", padx=(8, 4))
        search_entry = tk.Entry(
            search_wrap,
            textvariable=self._search_var,
            bg=BG_INPUT,
            fg=FG,
            insertbackground=FG,
            relief="flat",
            borderwidth=0,
            font=("Segoe UI", 9),
        )
        search_entry.pack(side="left", fill="x", expand=True, ipady=4)
        self._search_entry = search_entry
        tk.Label(search_wrap, textvariable=self._match_var, bg=BG_INPUT, fg=TEAL,
                 font=("Segoe UI", 8, "bold")).pack(side="right", padx=(4, 6))
        clear_btn = tk.Label(search_wrap, text="✕", bg=BG_INPUT, fg=FG_DIM,
                             font=("Segoe UI", 8, "bold"), cursor="hand2", padx=4)
        clear_btn.pack(side="right")
        clear_btn.bind("<Button-1>", lambda _e: self._search_var.set(""))

        # Row 2: Slot on left, action buttons on right
        row2 = tk.Frame(toolbar, bg=BG_CARD)
        row2.pack(fill="x", pady=(7, 0))
        slot_wrap = tk.Frame(row2, bg=BG_CARD)
        slot_wrap.pack(side="left")
        tk.Label(slot_wrap, text=ot("lbl_slot", self.lang), bg=BG_CARD, fg=FG_MUTED,
                 font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 6))
        ttk.Entry(slot_wrap, textvariable=self.launcher.variable("name"), width=18).pack(side="left")

        actions = tk.Frame(row2, bg=BG_CARD)
        actions.pack(side="right")
        ttk.Button(actions, text=ot("btn_import", self.lang), command=self.import_preset).pack(side="left", padx=(0, 5))
        ttk.Button(actions, text=ot("btn_export", self.lang), command=self.export_preset).pack(side="left", padx=(0, 5))
        ttk.Button(actions, text=ot("btn_from_room", self.lang), command=self.load_slot).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text=ot("btn_export_yaml", self.lang), style="Primary.TButton",
                   command=self.launcher.export_yaml).pack(side="left")

        # 2. Live Summary Strip
        self._summary_strip = tk.Frame(self, bg=BG_MAIN)
        self._summary_strip.pack(fill="x", pady=(0, 6))
        self._summary_pills_row = tk.Frame(self._summary_strip, bg=BG_MAIN)
        self._summary_pills_row.pack(fill="x")

        # Warning bar (hidden when clean)
        self._warn_box = tk.Frame(self, bg=WARN_BG, highlightbackground=WARN_BORDER, highlightthickness=1, padx=10, pady=5)
        self._warn_label = tk.Label(
            self._warn_box, text="", bg=WARN_BG, fg=WARN,
            font=("Segoe UI", 8, "bold"), anchor="w", justify="left", wraplength=600,
        )
        self._warn_label.pack(fill="x")
        self._warn_box.bind(
            "<Configure>",
            lambda e, lbl=self._warn_label: lbl.configure(wraplength=max(200, e.width - 24)),
        )

        # 3. Main Split Body: Left Category Rail + Right Scrollable Card Canvas
        body = tk.Frame(self, bg=BG_MAIN)
        body.pack(fill="both", expand=True)

        rail_outer = tk.Frame(body, bg=BG_RAIL, width=212, highlightbackground=BG_BORDER, highlightthickness=1)
        rail_outer.pack(side="left", fill="y", padx=(0, 12))
        rail_outer.pack_propagate(False)

        rail_pad = tk.Frame(rail_outer, bg=BG_RAIL, pady=6)
        rail_pad.pack(fill="both", expand=True)

        for idx, (cid, glyph, en_t, es_t, _en_s, _es_s) in enumerate(CATEGORIES):
            if idx == 6:
                tk.Frame(rail_pad, bg=BG_BORDER, height=1).pack(fill="x", padx=12, pady=6)
                tk.Label(rail_pad, text=ot("badge_dandori", self.lang), bg=BG_RAIL, fg=FG_DIM,
                         font=("Segoe UI", 7, "bold"), anchor="w").pack(fill="x", padx=14, pady=(0, 4))
            title = es_t if self.lang == "es" else en_t
            short_title = title.replace("Dandori · ", "")
            count = len(CATEGORY_ITEMS[cid])
            row = tk.Frame(rail_pad, bg=BG_RAIL, cursor="hand2")
            row.pack(fill="x", padx=6, pady=1)
            bar = tk.Frame(row, bg=BG_RAIL, width=3)
            bar.pack(side="left", fill="y")
            icon_lbl = tk.Label(row, text=glyph, bg=BG_RAIL, fg=FG_MUTED, font=("Segoe UI", 9), width=2)
            icon_lbl.pack(side="left", padx=(6, 4), pady=7)
            name_lbl = tk.Label(row, text=short_title, bg=BG_RAIL, fg=FG_MUTED,
                                font=("Segoe UI", 9), anchor="w")
            name_lbl.pack(side="left", fill="x", expand=True, pady=7)
            cnt_lbl = tk.Label(row, text=str(count), bg=BG_INPUT, fg=FG_DIM,
                               font=("Segoe UI", 7, "bold"), padx=6, pady=1)
            cnt_lbl.pack(side="right", padx=(4, 8))
            for w in (row, icon_lbl, name_lbl, cnt_lbl):
                w.bind("<Button-1>", lambda _e, c=cid: self.select_category(c))
            self._nav_items[cid] = (row, bar, icon_lbl, name_lbl, cnt_lbl)

        # Right scrollable canvas
        canvas_wrap = tk.Frame(body, bg=BG_MAIN)
        canvas_wrap.pack(side="left", fill="both", expand=True)
        self.canvas = tk.Canvas(canvas_wrap, bg=BG_MAIN, highlightthickness=0, yscrollincrement=26)
        self.scrollbar = ttk.Scrollbar(canvas_wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.cards_frame = tk.Frame(self.canvas, bg=BG_MAIN)
        self._canvas_win = self.canvas.create_window((0, 0), window=self.cards_frame, anchor="nw")
        self.cards_frame.bind("<Configure>", lambda _e: self._sync_scrollregion())
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self._bind_wheel_recursive(canvas_wrap)

    def _on_canvas_configure(self, event):
        self.canvas.itemconfigure(self._canvas_win, width=event.width)
        self._sync_scrollregion()

    def _sync_scrollregion(self):
        h = max(self.cards_frame.winfo_reqheight(), 1)
        w = max(self.canvas.winfo_width(), self.cards_frame.winfo_reqwidth(), 1)
        self.canvas.configure(scrollregion=(0, 0, w, h))
        ch = self.canvas.winfo_height()
        if ch > 1 and h <= ch:
            self.canvas.yview_moveto(0.0)

    def _reset_scroll(self):
        self._sync_scrollregion()
        self.canvas.yview_moveto(0.0)

    def _style_preset_pills(self):
        for pid, lbl in self._preset_btns.items():
            if pid == self.active_preset:
                lbl.configure(bg=BG_ACTIVE, fg=ACCENT, highlightbackground=ACCENT)
            else:
                lbl.configure(bg=BG_INPUT, fg=FG_MUTED, highlightbackground=BG_BORDER)

    def _style_nav(self):
        searching = bool(self._search_var.get().strip())
        for cid, (row, bar, icon_lbl, name_lbl, cnt_lbl) in self._nav_items.items():
            active = (not searching) and cid == self.active_category
            bg = BG_ACTIVE if active else BG_RAIL
            row.configure(bg=bg)
            bar.configure(bg=ACCENT if active else BG_RAIL)
            icon_lbl.configure(bg=bg, fg=ACCENT if active else FG_MUTED)
            name_lbl.configure(
                bg=bg,
                fg=FG if active else FG_MUTED,
                font=("Segoe UI", 9, "bold" if active else "normal"),
            )
            cnt_lbl.configure(bg="#27443d" if active else BG_INPUT, fg=ACCENT if active else FG_DIM)

    def select_category(self, cid: str):
        self.active_category = cid
        if self._search_var.get():
            self._search_var.set("")
            return
        self._refresh_pending = False
        self._refreshing = False
        self._render_category()

    def _bind_wheel_recursive(self, widget):
        def _scroll(event):
            first, last = self.canvas.yview()
            if first <= 0.0 and last >= 1.0:
                self.canvas.yview_moveto(0.0)
                return "break"
            if getattr(event, "num", None) in (4, 5):
                steps = 1 if event.num == 4 else -1
            elif sys.platform == "darwin":
                steps = int(event.delta)
            else:
                steps = int(event.delta / 120) if abs(event.delta) >= 120 else (1 if event.delta > 0 else -1)
            if not steps:
                return "break"
            if steps > 0 and first <= 0.0:
                self.canvas.yview_moveto(0.0)
                return "break"
            if steps < 0 and last >= 1.0:
                return "break"
            self.canvas.yview_scroll(-steps * 3, "units")
            return "break"

        def _attach(w):
            for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                w.bind(ev, _scroll, add="+")
            if isinstance(w, (ttk.Combobox, tk.Scale)):
                return
            for ch in w.winfo_children():
                _attach(ch)

        _attach(widget)

    # ───────────────────────── Traces ─────────────────────────
    def _attach_traces(self):
        self._search_var.trace_add("write", lambda *_: self._render_category())
        for var in self.settings.values():
            var.trace_add("write", lambda *_: self._schedule_refresh())
        for key, choices in self.ap_choices.items():
            if key == "dandori_preset":
                continue
            self.launcher.variable(key, choices is None).trace_add("write", lambda *_: self._schedule_refresh())
        for key, choices in QOL_CHOICES.items():
            self.launcher.variable(key, choices is None).trace_add("write", lambda *_: self._schedule_refresh())

    def _schedule_refresh(self):
        if getattr(self, "_refreshing", False) or self._refresh_pending:
            return
        self._refresh_pending = True
        self.after_idle(self._run_refresh)

    def _run_refresh(self):
        self._refresh_pending = False
        self.refresh_dependencies()

    # ───────────────────────── Option Rendering ─────────────────────────
    def _item_text(self, kind: str, key: str) -> tuple[str, str, dict]:
        if kind == "ap":
            return ap_meta(key, self.lang)
        if kind == "qol":
            return qol_meta(key, self.lang)
        _, en_label, _, en_desc = self.dandori_meta_map[key]
        label, desc = dandori_meta(key, en_label, en_desc, self.lang)
        return label, desc, {}

    def _render_category(self):
        self._style_nav()
        self._row_refs.clear()
        for child in self.cards_frame.winfo_children():
            child.destroy()

        query = self._search_var.get().strip().casefold()
        if query:
            items = []
            for cid in self.categories:
                for kind, key in CATEGORY_ITEMS[cid]:
                    label, desc, choices_meta = self._item_text(kind, key)
                    hay = f"{key} {label} {desc} {' '.join(t[0] for t in choices_meta.values())}".casefold()
                    if query in hay:
                        items.append((kind, key))
            self._match_var.set(ot("matches_fmt", self.lang, n=len(items)))
            title = f"Search: \"{self._search_var.get().strip()}\"" if self.lang == "en" else f"Búsqueda: \"{self._search_var.get().strip()}\""
            subtitle = ot("cat_header_count", self.lang, n=len(items))
        else:
            self._match_var.set("")
            cat = next(c for c in CATEGORIES if c[0] == self.active_category)
            items = list(CATEGORY_ITEMS[self.active_category])
            title = cat[3] if self.lang == "es" else cat[2]
            subtitle = cat[5] if self.lang == "es" else cat[4]

        # Header card
        head_outer = tk.Frame(self.cards_frame, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1)
        head_outer.pack(fill="x", pady=(0, 10))
        head = tk.Frame(head_outer, bg=BG_CARD, padx=16, pady=12)
        head.pack(fill="x")
        left_h = tk.Frame(head, bg=BG_CARD)
        left_h.pack(side="left", fill="x", expand=True)
        tk.Label(left_h, text=title, bg=BG_CARD, fg=FG, font=("Segoe UI", 13, "bold")).pack(anchor="w")
        tk.Label(left_h, text=subtitle, bg=BG_CARD, fg=FG_MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(1, 0))
        tk.Label(head, text=ot("cat_header_count", self.lang, n=len(items)), bg=BG_INPUT, fg=TEAL,
                 font=("Segoe UI", 8, "bold"), padx=9, pady=3).pack(side="right")

        if not items:
            empty = tk.Frame(self.cards_frame, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1, padx=24, pady=36)
            empty.pack(fill="x")
            tk.Label(empty, text=ot("all_options_empty", self.lang), bg=BG_CARD, fg=FG_MUTED,
                     font=("Segoe UI", 10)).pack()
            self._bind_wheel_recursive(self.cards_frame)
            self._reset_scroll()
            self.after_idle(self._reset_scroll)
            return

        # Notice card for local Quality of Life category
        if self.active_category == "qol" and not query:
            notice = tk.Frame(self.cards_frame, bg="#17262d", highlightbackground="#294854", highlightthickness=1, padx=12, pady=7)
            notice.pack(fill="x", pady=(0, 10))
            notice_lbl = tk.Label(
                notice, text=ot("qol_local_notice", self.lang), bg="#17262d", fg=TEAL,
                font=("Segoe UI", 8, "bold"), anchor="w", justify="left", wraplength=520,
            )
            notice_lbl.pack(fill="x")
            notice.bind(
                "<Configure>",
                lambda e, lbl=notice_lbl: lbl.configure(wraplength=max(200, e.width - 28)),
            )

        # Legend for AP categories
        if any(kind == "ap" and (k in LOGIC_ONLY_KEYS or k in PARTIAL_KEYS or k in NEW_KEYS) for kind, k in items):
            legend = tk.Frame(self.cards_frame, bg=BG_INPUT, highlightbackground=BG_BORDER, highlightthickness=1, padx=12, pady=6)
            legend.pack(fill="x", pady=(0, 10))
            legend_lbl = tk.Label(
                legend, text=ot("badge_legend", self.lang), bg=BG_INPUT, fg=FG_MUTED,
                font=("Segoe UI", 8), anchor="w", justify="left", wraplength=480,
            )
            legend_lbl.pack(fill="x")
            legend.bind(
                "<Configure>",
                lambda e, lbl=legend_lbl: lbl.configure(wraplength=max(200, e.width - 28)),
            )

        # Options card container
        card = tk.Frame(self.cards_frame, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1)
        card.pack(fill="x", pady=(0, 10))

        for idx, (kind, key) in enumerate(items):
            if idx > 0:
                tk.Frame(card, bg=BG_BORDER, height=1).pack(fill="x", padx=16)
            self._render_option_row(card, kind, key, idx)

        if self.active_category == "checks" and not query:
            tk.Label(
                self.cards_frame, text=ot("auto_note", self.lang),
                bg=BG_MAIN, fg=FG_DIM, font=("Segoe UI", 8), anchor="w",
            ).pack(fill="x", pady=(0, 6))

        self._bind_wheel_recursive(self.cards_frame)
        self.refresh_dependencies()
        self.cards_frame.update_idletasks()
        self._reset_scroll()
        self.after_idle(self._reset_scroll)

    def _render_option_row(self, parent: tk.Frame, kind: str, key: str, idx: int):
        bg = BG_CARD if idx % 2 == 0 else BG_ROW_ALT
        row = tk.Frame(parent, bg=bg, padx=16, pady=11)
        row.pack(fill="x")

        label_text, desc_text, choices_meta = self._item_text(kind, key)
        var = (
            self.launcher.variable(key, self.ap_choices[key] is None)
            if kind == "ap"
            else (
                self.launcher.variable(key, QOL_CHOICES[key] is None)
                if kind == "qol"
                else self.settings[key]
            )
        )

        text_col = tk.Frame(row, bg=bg)
        text_col.pack(side="left", fill="x", expand=True, padx=(0, 16))
        title_line = tk.Frame(text_col, bg=bg)
        title_line.pack(anchor="w")
        title_lbl = tk.Label(title_line, text=label_text, bg=bg, fg=FG, font=("Segoe UI", 10, "bold"))
        title_lbl.pack(side="left")
        if kind == "qol":
            tk.Label(title_line, text=ot("badge_local", self.lang), bg="#193238", fg=TEAL,
                     font=("Segoe UI", 7, "bold"), padx=5, pady=1).pack(side="left", padx=(6, 0))
        if key in NEW_KEYS:
            tk.Label(title_line, text=ot("badge_new", self.lang), bg=BG_ACTIVE, fg=ACCENT,
                     font=("Segoe UI", 7, "bold"), padx=5, pady=1).pack(side="left", padx=(6, 0))
        if key in LOGIC_ONLY_KEYS:
            tk.Label(title_line, text=ot("badge_logic_only", self.lang), bg="#2a2136", fg="#c7a4ff",
                     font=("Segoe UI", 7, "bold"), padx=5, pady=1).pack(side="left", padx=(6, 0))
        elif key in PARTIAL_KEYS:
            tk.Label(title_line, text=ot("badge_partial", self.lang), bg="#2f2a19", fg=WARN,
                     font=("Segoe UI", 7, "bold"), padx=5, pady=1).pack(side="left", padx=(6, 0))

        desc_lbl = tk.Label(text_col, text=desc_text, bg=bg, fg=FG_MUTED, font=("Segoe UI", 8),
                            anchor="w", justify="left", wraplength=430)
        desc_lbl.pack(anchor="w", pady=(2, 0))

        ctrl_col = tk.Frame(row, bg=bg)
        ctrl_col.pack(side="right", anchor="center")

        ref: dict = {"title": title_lbl, "desc": desc_lbl, "base_desc": desc_text, "bg": bg, "kind": kind, "key": key}

        # Special case: creatureWeights button
        if key == "creatureWeights":
            badge_var = tk.StringVar()
            self._update_weight_badge(badge_var)
            tk.Label(ctrl_col, textvariable=badge_var, bg=BG_INPUT, fg=TEAL,
                     font=("Segoe UI", 8, "bold"), padx=8, pady=4).pack(side="left", padx=(0, 8))
            btn = ttk.Button(ctrl_col, text=ot("weights_edit", self.lang),
                             command=lambda bv=badge_var: self.edit_weights(bv))
            btn.pack(side="left")
            ref["widgets"] = [btn]
            self._row_refs[(kind, key)] = ref
            return

        # Boolean toggle switch
        is_bool = isinstance(var, tk.BooleanVar)
        if is_bool:
            sw = ToggleSwitch(ctrl_col, var, bg=bg)
            sw.pack(side="right")
            for w in (title_lbl, desc_lbl):
                w.configure(cursor="hand2")
                w.bind("<Button-1>", lambda _e, s=sw: s._clicked())
            ref["switch"] = sw
            self._row_refs[(kind, key)] = ref
            return

        # Choice controls (segmented pills for 2-3, combobox for 4+)
        choices = (
            self.ap_choices[key]
            if kind == "ap"
            else (
                QOL_CHOICES[key]
                if kind == "qol"
                else (("even", "lowWeighted") if key == "randIntFunction" else None)
            )
        )
        if isinstance(choices, tuple):
            if len(choices) <= 3:
                pill_track = tk.Frame(ctrl_col, bg=BG_INPUT, highlightbackground=BG_BORDER, highlightthickness=1, padx=2, pady=2)
                pill_track.pack(side="right")
                pills: dict[str, tk.Label] = {}
                for cval in choices:
                    clabel = choices_meta[cval][0] if cval in choices_meta else ("Low weighted" if cval == "lowWeighted" and self.lang == "en" else ("Pesos bajos" if cval == "lowWeighted" else cval.title()))
                    pl = tk.Label(pill_track, text=clabel, bg=BG_INPUT, fg=FG_MUTED,
                                  font=("Segoe UI", 8, "bold"), padx=9, pady=4, cursor="hand2")
                    pl.pack(side="left", padx=1)
                    pl.bind("<Button-1>", lambda _e, v=var, val=cval, k=kind, ky=key: self._pick_pill(k, ky, v, val))
                    pills[cval] = pl
                ref["pills"] = pills
                ref["var"] = var
                ref["choices_meta"] = choices_meta
                self._row_refs[(kind, key)] = ref
                self._paint_pills(ref, disabled=False)
                return
            else:
                display_by_key = {c: choices_meta[c][0] if c in choices_meta else c for c in choices}
                key_by_display = {v: k for k, v in display_by_key.items()}
                disp_var = tk.StringVar(value=display_by_key.get(var.get(), choices[0]))
                combo = ttk.Combobox(ctrl_col, textvariable=disp_var, values=tuple(display_by_key.values()),
                                     state="readonly", width=22)
                combo.pack(side="right")
                combo.bind("<<ComboboxSelected>>", lambda _e, dv=disp_var, v=var, km=key_by_display: v.set(km.get(dv.get(), choices[0])))
                ref["widgets"] = [combo]
                ref["var"] = var
                ref["disp_var"] = disp_var
                ref["display_by_key"] = display_by_key
                ref["choices_meta"] = choices_meta
                self._row_refs[(kind, key)] = ref
                return

        # Numeric stepper (+ optional slider)
        lo, hi, suffix = _int_bounds(kind, key)
        if _uses_slider(kind, key):
            val_lbl = tk.Label(ctrl_col, text=f"{var.get()}{suffix}", bg=BG_INPUT, fg=ACCENT,
                               font=("Segoe UI", 9, "bold"), width=6, pady=3)
            val_lbl.pack(side="right", padx=(6, 0))
            def _on_slide(val_str, v=var, vl=val_lbl, sf=suffix):
                iv = int(round(float(val_str)))
                if str(iv) != str(v.get()):
                    v.set(str(iv))
                vl.configure(text=f"{iv}{sf}")
            scale = tk.Scale(
                ctrl_col, from_=lo, to=hi, orient="horizontal", length=148,
                showvalue=False, bg=bg, troughcolor=BG_BORDER, activebackground=ACCENT,
                highlightthickness=0, bd=0, sliderrelief="flat", sliderlength=14, width=6,
                command=_on_slide,
            )
            try:
                scale.set(max(lo, min(hi, int(var.get()))))
            except (ValueError, tk.TclError):
                scale.set(lo)
            scale.pack(side="right")
            def _sync_scale(*_, s=scale, vl=val_lbl, v=var, sf=suffix):
                try:
                    iv = max(lo, min(hi, int(v.get())))
                    s.set(iv)
                    vl.configure(text=f"{iv}{sf}")
                except (ValueError, tk.TclError):
                    pass
            ref["scale"] = scale
            ref["val_lbl"] = val_lbl
            ref["sync_fn"] = _sync_scale
            ref["widgets"] = [scale]
            self._row_refs[(kind, key)] = ref
            return

        # Compact integer stepper (auto-clamps typed values to [lo, hi])
        def _clamp(v=var, mn=lo, mx=hi):
            raw = str(v.get()).strip()
            try:
                cur = int(raw)
            except (ValueError, tk.TclError):
                fallback = DEFAULTS.get(key, mn) if kind == "dandori" else mn
                try:
                    cur = int(fallback)
                except (ValueError, TypeError):
                    cur = mn
            clamped = max(mn, min(mx, cur))
            if str(clamped) != raw:
                v.set(str(clamped))
            return clamped

        def _step(delta, v=var, mn=lo, mx=hi, cl=_clamp):
            cur = cl()
            v.set(str(max(mn, min(mx, cur + delta))))

        minus_b = tk.Label(ctrl_col, text="−", bg=BG_INPUT, fg=FG, font=("Segoe UI", 10, "bold"),
                           width=3, pady=3, cursor="hand2", highlightbackground=BG_BORDER, highlightthickness=1)
        minus_b.pack(side="left")
        entry = ttk.Entry(ctrl_col, textvariable=var, width=6, justify="center")
        entry.pack(side="left", padx=4)
        entry.bind("<FocusOut>", lambda _e, cl=_clamp: cl())
        entry.bind("<Return>", lambda _e, cl=_clamp: cl())
        plus_b = tk.Label(ctrl_col, text="+", bg=BG_INPUT, fg=FG, font=("Segoe UI", 10, "bold"),
                          width=3, pady=3, cursor="hand2", highlightbackground=BG_BORDER, highlightthickness=1)
        plus_b.pack(side="left")
        minus_b.bind("<Button-1>", lambda _e: _step(-1))
        plus_b.bind("<Button-1>", lambda _e: _step(1))
        ref["widgets"] = [entry]
        ref["steppers"] = (minus_b, plus_b)
        ref["clamp"] = _clamp
        self._row_refs[(kind, key)] = ref

    def _pick_pill(self, kind: str, key: str, var: tk.Variable, value: str):
        ref = self._row_refs.get((kind, key))
        if ref and ref.get("disabled"):
            return
        var.set(value)

    def _paint_pills(self, ref: dict, disabled: bool):
        current = ref["var"].get()
        for cval, pl in ref["pills"].items():
            active = (cval == current)
            if disabled:
                pl.configure(bg=BG_INPUT, fg="#485a6f", cursor="arrow")
            elif active:
                pl.configure(bg=BG_ACTIVE, fg=ACCENT, cursor="hand2")
            else:
                pl.configure(bg=BG_INPUT, fg=FG_MUTED, cursor="hand2")

    def _update_weight_badge(self, badge_var: tk.StringVar):
        try:
            w = json.loads(self.settings["creatureWeights"].get())
            n = len(w) if isinstance(w, dict) else 0
        except (ValueError, TypeError):
            n = 0
        badge_var.set(f"{n} custom" if self.lang == "en" else f"{n} ajust.")

    # ───────────────────────── Dependencies & Summary ─────────────────────────
    def refresh_dependencies(self):
        if getattr(self, "_refreshing", False):
            return
        self._refreshing = True
        try:
            self._refresh_dependencies_impl()
        finally:
            self._refreshing = False

    def _refresh_dependencies_impl(self):
        values = {}
        for key, var in self.settings.items():
            try:
                values[key] = var.get()
            except tk.TclError:
                values[key] = DEFAULTS[key]

        inactive_d = availability(values)
        goal = self.launcher.variable("goal").get()
        if goal == "expand_field" and not self.launcher.variable("flarlic_logic", True).get():
            self.launcher.variable("flarlic_logic", True).set(True)
        if self.launcher.variable("include_night", True).get() and not self.launcher.variable("rescue_logic", True).get():
            self.launcher.variable("rescue_logic", True).set(True)
        onion_var = self.launcher.variable("randomize_onions")
        onion_mode = onion_var.get()
        if onion_mode not in ("all", "all_except_red", "local"):
            onion_mode = "all_except_red"
            onion_var.set(onion_mode)
        want_onion_logic = (onion_mode != "local")
        want_red = (onion_mode == "all")
        ol_var = self.launcher.variable("onion_logic", True)
        if ol_var.get() != want_onion_logic:
            ol_var.set(want_onion_logic)
        rr_var = self.launcher.variable("randomize_red_onion", True)
        if rr_var.get() != want_red:
            rr_var.set(want_red)

        story_active = any(
            self.launcher.variable(k, True).get()
            for k in ("onion_logic", "flarlic_logic", "rescue_logic", "oatchi_logic")
        )
        ap_disabled = {
            "treasure_goal_percentage": (goal != "treasure_hunt", "Available for Treasure Hunt goal." if self.lang == "en" else "Disponible solo con Caza de tesoros."),
            "area_goal_percentage": (goal != "unlock_areas", "Available for Unlock Areas goal." if self.lang == "en" else "Disponible solo con Desbloquear áreas."),
            "individual_cave_keys": (not self.launcher.variable("include_caves", True).get(), "Enable Include Caves first." if self.lang == "en" else "Activa Incluir cuevas primero."),
            "dandori_cave_keys": (not self.launcher.variable("include_caves", True).get(), "Enable Include Caves first." if self.lang == "en" else "Activa Incluir cuevas primero."),
            "randomize_red_onion": (not self.launcher.variable("onion_logic", True).get(), "Enable Onion Logic first." if self.lang == "en" else "Activa Lógica de cebollas primero."),
            "flarlic_logic": (goal == "expand_field", "Required by Expand Field goal." if self.lang == "en" else "Obligatorio en Ampliar escuadrón."),
            "rescue_logic": (self.launcher.variable("include_night", True).get(), "Required by Night Expeditions." if self.lang == "en" else "Obligatorio en Expediciones nocturnas."),
            "key_placement": (not self.launcher.variable("include_caves", True).get(), "Enable Include Caves first." if self.lang == "en" else "Activa Incluir cuevas primero."),
            "story_placement": (not story_active, "Enable at least one story option first." if self.lang == "en" else "Activa una opción de historia primero."),
            "token_placement": (goal != "treasure_hunt", "Available for Treasure Hunt goal." if self.lang == "en" else "Disponible solo con Caza de tesoros."),
        }

        onions_local = (onion_mode == "local")
        if not onions_local and self.settings["randAllOnions"].get():
            self.settings["randAllOnions"].set(False)
            values["randAllOnions"] = False
        onion_vanilla_reason = (
            "Only available when Randomize Pikmin Onions is set to Local."
            if self.lang == "en"
            else "Solo disponible cuando Randomizar cebollas Pikmin está en Local."
        )
        for (kind, key), ref in self._row_refs.items():
            dis = False
            reason = ""
            if kind == "ap" and key in ap_disabled:
                dis, reason = ap_disabled[key]
            elif kind == "dandori" and key in ("randAllOnions", "retainOSTOnions") and not onions_local:
                dis = True
                reason = onion_vanilla_reason
            elif kind == "dandori" and key in inactive_d:
                dis = True
                reason = disabled_reason(key, inactive_d[key], values, self.lang)
            ref["disabled"] = dis
            ref["title"].configure(fg=FG_DIM if dis else FG)

            desc = ref["base_desc"]
            if dis and reason:
                desc = reason
            elif "choices_meta" in ref and "var" in ref:
                cm = ref["choices_meta"].get(ref["var"].get())
                if cm:
                    desc = cm[1]
            ref["desc"].configure(text=desc, fg=WARN if (dis and kind == "ap" and goal in ("expand_field",) and key == "flarlic_logic") else (FG_DIM if dis else FG_MUTED))

            if "switch" in ref:
                ref["switch"].set_disabled(dis)
            if "pills" in ref:
                self._paint_pills(ref, disabled=dis)
            if "disp_var" in ref and "display_by_key" in ref:
                ref["disp_var"].set(ref["display_by_key"].get(ref["var"].get(), ref["var"].get()))
            if "sync_fn" in ref:
                ref["sync_fn"]()
            if "val_lbl" in ref:
                ref["val_lbl"].configure(fg=FG_DIM if dis else ACCENT)
            for w in ref.get("widgets", ()):
                if isinstance(w, tk.Scale):
                    w.configure(state="disabled" if dis else "normal")
                elif isinstance(w, (ttk.Checkbutton, ttk.Entry, ttk.Combobox, ttk.Button)):
                    w.state(["disabled"] if dis else ["!disabled"])

        self._render_summary(values, story_active)

    def _render_summary(self, values: dict, story_active: bool):
        for w in self._summary_pills_row.winfo_children():
            w.destroy()

        goal = self.launcher.variable("goal").get()
        _, _, goal_choices = ap_meta("goal", self.lang)
        goal_lbl = goal_choices.get(goal, (goal, ""))[0]
        if goal == "treasure_hunt":
            goal_lbl += f" · {self.launcher.variable('treasure_goal_percentage').get()}%"
        elif goal == "unlock_areas":
            goal_lbl += f" · {self.launcher.variable('area_goal_percentage').get()}%"

        scope = self.launcher.variable("area_scope").get()
        _, _, scope_choices = ap_meta("area_scope", self.lang)
        scope_lbl = scope_choices.get(scope, (scope, ""))[0]

        caves_on = self.launcher.variable("include_caves", True).get()
        onion_mode = self.launcher.variable("randomize_onions").get()
        onion_lbl = {
            "all": ot("summary_all", self.lang),
            "all_except_red": ot("summary_no_red", self.lang),
            "local": ot("summary_local", self.lang),
        }.get(onion_mode, onion_mode)
        cs_on = self.launcher.variable("creaturesanity", True).get()
        d_on = bool(values.get("randCreatures") or values.get("randTreasures") or values.get("randObjects"))

        chips = [
            (f"{ot('summary_goal', self.lang)}: {goal_lbl}", ACCENT, BG_ACTIVE),
            (f"{ot('summary_areas', self.lang)}: {scope_lbl}", TEAL, BG_CARD),
            (f"{ot('summary_caves', self.lang)}: {ot('summary_on', self.lang) if caves_on else ot('summary_off', self.lang)}", FG if caves_on else FG_DIM, BG_CARD),
            (f"{ot('summary_onions', self.lang)}: {onion_lbl}", WARN if onion_mode == "all" else (TEAL if onion_mode == "all_except_red" else FG_DIM), BG_CARD),
            (f"Creaturesanity: {ot('summary_on', self.lang) if cs_on else ot('summary_off', self.lang)}", ACCENT if cs_on else FG_DIM, BG_CARD),
            (f"{ot('summary_dandori', self.lang)}: {ot('summary_on', self.lang) if d_on else ot('summary_off', self.lang)}", TEAL if d_on else FG_DIM, BG_CARD),
        ]
        for text, fg, bg in chips:
            tk.Label(self._summary_pills_row, text=text, bg=bg, fg=fg,
                     font=("Segoe UI", 8, "bold"), padx=9, pady=3,
                     highlightbackground=BG_BORDER, highlightthickness=1).pack(side="left", padx=(0, 6))

        msgs = []
        if values.get("randPortals"):
            msgs.append(ot("warn_portals", self.lang))
        if values.get("randDisabled"):
            msgs.append(ot("warn_disabled", self.lang))
        if values.get("forceCaves"):
            msgs.append(ot("warn_force_caves", self.lang))
        if values.get("gatesDrop"):
            msgs.append(ot("warn_gates_drop", self.lang))
        try:
            sf = int(values.get("startingFlarlics", 0))
        except (ValueError, TypeError):
            sf = 0
        if story_active and (values.get("randStartingOnion") or values.get("randAllOnions") or sf > 0):
            msgs.append(ot("warn_starting", self.lang))
        if values.get("randCreatures"):
            if not values.get("retainNonBosses"):
                msgs.append(ot("warn_common_boss", self.lang))
            if values.get("randGenerateNums"):
                msgs.append(ot("warn_rand_qty", self.lang, n=values.get("randGenerateNumLimit", 1)))
            if values.get("randBossGenerateNums"):
                msgs.append(ot("warn_boss_qty", self.lang, n=values.get("randBossGenerateNumLimit", 1)))

        if msgs:
            self._warn_label.configure(text="⚠  " + "  ·  ".join(msgs))
            if not self._warn_box.winfo_ismapped():
                self._warn_box.pack(fill="x", pady=(0, 8), after=self._summary_strip)
        else:
            if self._warn_box.winfo_ismapped():
                self._warn_box.pack_forget()

    # ───────────────────────── Presets & Weights ─────────────────────────
    def _pick_preset(self, pid: str, values: dict):
        self.active_preset = pid
        self._style_preset_pills()
        self.apply_preset(values)

    def apply_ap_profile(self):
        self._pick_preset("balanced", DEFAULTS | AP_SAFE_OVERRIDES)

    def collect(self):
        values = {key: var.get() for key, var in self.settings.items()}
        inactive = availability(values)
        for key in inactive:
            values[key] = DEFAULTS[key]
        converted = {}
        for key, value in values.items():
            if type(DEFAULTS[key]) is int:
                converted[key] = int(value)
            elif type(DEFAULTS[key]) is dict:
                converted[key] = json.loads(value)
            else:
                converted[key] = value
        return prepare_settings(validate(converted), DEFAULTS)

    def save_preset(self):
        self.preset_path.parent.mkdir(parents=True, exist_ok=True)
        self.preset_path.write_text(json.dumps(self.collect(), indent=2), encoding="utf-8")

    def apply_preset(self, values):
        for key, value in validate(values).items():
            self.settings[key].set(json.dumps(value) if type(value) is dict else value)
        self.refresh_dependencies()

    def import_preset(self):
        path = filedialog.askopenfilename(filetypes=(("JSON", "*.json"),))
        if path:
            try:
                self.active_preset = ""
                self._style_preset_pills()
                self.apply_preset(json.loads(Path(path).read_text(encoding="utf-8")))
            except (OSError, ValueError) as exc:
                messagebox.showerror(ot("preset_err_title", self.lang), str(exc))

    def export_preset(self):
        try:
            values = self.collect()
            path = filedialog.asksaveasfilename(defaultextension=".json", initialfile="Pikmin4APPreset.json")
            if path:
                Path(path).write_text(json.dumps(values, indent=2), encoding="utf-8")
        except (OSError, ValueError) as exc:
            messagebox.showerror(ot("preset_err_title", self.lang), str(exc))

    def load_slot(self):
        bridge = getattr(self.launcher, "active_bridge", None)
        try:
            if not bridge:
                raise ValueError(ot("room_need_conn", self.lang))
            self.apply_preset(json.loads((bridge / "dandori-slot-preset.json").read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            messagebox.showerror(ot("room_err_title", self.lang), str(exc))

    def edit_weights(self, badge_var: tk.StringVar | None = None):
        try:
            weights = json.loads(self.settings["creatureWeights"].get())
            prepare_settings(DEFAULTS | {"creatureWeights": weights}, DEFAULTS)
        except (ValueError, TypeError) as exc:
            messagebox.showerror(ot("weights_err_title", self.lang), str(exc))
            return
        win = tk.Toplevel(self)
        win.title(ot("weights_title", self.lang))
        win.configure(bg=BG_MAIN)
        win.transient(self.winfo_toplevel())
        win.geometry("480x500")
        tk.Label(win, text=ot("weights_hint", self.lang), bg=BG_MAIN, fg=FG_MUTED,
                 font=("Segoe UI", 9)).pack(anchor="w", padx=14, pady=(12, 8))
        tree_wrap = tk.Frame(win, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1)
        tree_wrap.pack(fill="both", expand=True, padx=14)
        tree = ttk.Treeview(tree_wrap, columns=("weight",), show="tree headings", selectmode="browse")
        tree.heading("#0", text=ot("weights_col_creature", self.lang))
        tree.heading("weight", text=ot("weights_col_weight", self.lang))
        tree.column("#0", width=310)
        tree.column("weight", width=85, anchor="center")
        tree.pack(side="left", fill="both", expand=True)
        sc = ttk.Scrollbar(tree_wrap, orient="vertical", command=tree.yview)
        sc.pack(side="right", fill="y")
        tree.configure(yscrollcommand=sc.set)
        for name in CREATURE_NAMES:
            tree.insert("", "end", iid=name, text=name, values=(weights.get(name, 1),))
        val_var = tk.StringVar(value="1")
        tree.bind(
            "<<TreeviewSelect>>",
            lambda _e: val_var.set(str(tree.item(tree.selection()[0], "values")[0])) if tree.selection() else None,
        )
        bar = tk.Frame(win, bg=BG_MAIN, pady=12)
        bar.pack(fill="x", padx=14)
        ttk.Spinbox(bar, from_=0, to=100, textvariable=val_var, width=6).pack(side="left")

        def apply_one():
            try:
                num = int(val_var.get())
                if not 0 <= num <= 100 or not tree.selection():
                    raise ValueError()
                tree.item(tree.selection()[0], values=(num,))
            except ValueError:
                messagebox.showerror(ot("weights_err_title", self.lang), ot("weights_err_range", self.lang), parent=win)

        ttk.Button(bar, text=ot("weights_apply", self.lang), command=apply_one).pack(side="left", padx=6)
        ttk.Button(bar, text=ot("weights_reset", self.lang),
                   command=lambda: [tree.item(n, values=(1,)) for n in CREATURE_NAMES]).pack(side="left")

        def save_weights():
            result = {n: int(tree.item(n, "values")[0]) for n in CREATURE_NAMES if int(tree.item(n, "values")[0]) != 1}
            try:
                prepare_settings(DEFAULTS | {"creatureWeights": result}, DEFAULTS)
            except ValueError as exc:
                messagebox.showerror(ot("weights_err_title", self.lang), str(exc), parent=win)
                return
            self.settings["creatureWeights"].set(json.dumps(result))
            if badge_var is not None:
                self._update_weight_badge(badge_var)
            win.destroy()

        ttk.Button(bar, text=ot("weights_save", self.lang), style="Primary.TButton", command=save_weights).pack(side="right")
        win.grab_set()
