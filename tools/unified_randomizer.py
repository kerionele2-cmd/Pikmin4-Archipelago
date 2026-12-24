"""Embedded editor for AP rules and map generation."""
import json
from pathlib import Path
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from tools.dandori_dialog import AP_FIELDS
from tools.dandori_preset import DEFAULTS, GROUPS, validate
from tools.dandori_rules import availability, prepare_settings, warnings, CREATURE_NAMES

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


class HoverHelp:
    """Small pointer-anchored help for controls and combobox entries."""
    def __init__(self, owner):
        self.owner = owner
        self.window = None
        self.timer = None
        self.text = ""
        self.position = (0, 0)

    def hide(self, *_):
        if self.timer:
            self.owner.after_cancel(self.timer)
            self.timer = None
        if self.window:
            self.window.destroy()
            self.window = None

    def move(self, x, y, description):
        self.position = (int(x), int(y))
        self.text = description() if callable(description) else description
        if not self.text:
            self.hide()
        elif self.window:
            self.label.configure(text=self.text)
            self.window.update_idletasks()
            self.place()
        elif not self.timer:
            self.timer = self.owner.after(450, self.show)

    def show(self):
        self.timer = None
        if not self.text:
            return
        self.window = tk.Toplevel(self.owner)
        self.window.wm_overrideredirect(True)
        self.window.wm_attributes("-topmost", True)
        self.label = tk.Label(self.window, text=self.text, background="#26374a", foreground="#e6eff8",
                              relief="solid", borderwidth=1, font=("Segoe UI", 10), justify="left",
                              wraplength=360, padx=10, pady=7)
        self.label.pack()
        self.window.update_idletasks()
        self.place()

    def place(self):
        x, y = self.position
        width, height = self.window.winfo_reqwidth(), self.window.winfo_reqheight()
        x = max(0, min(x - width // 2, self.owner.winfo_screenwidth() - width))
        y = max(0, y - height - 12)
        self.window.wm_geometry(f"+{x}+{y}")

    def attach(self, widget, description):
        widget.bind("<Enter>", lambda e: self.move(e.x_root, e.y_root, description), add="+")
        widget.bind("<Motion>", lambda e: self.move(e.x_root, e.y_root, description), add="+")
        widget.bind("<Leave>", self.hide, add="+")
        widget.bind("<ButtonPress>", self.hide, add="+")
        widget.bind("<Destroy>", self.hide, add="+")

    def attach_choices(self, widget, choices, details, fallback):
        # Tk creates a separate listbox for the combobox popup.
        try:
            popup = widget.tk.call("ttk::combobox::PopdownWindow", str(widget))
            listbox = str(popup) + ".f.l"
            def on_motion(y, x_root, y_root):
                index = int(widget.tk.call(listbox, "nearest", y))
                value = str(widget.tk.call(listbox, "get", index))
                self.move(x_root, y_root, details.get(value, fallback))
            callback = widget.register(on_motion)
            hide = widget.register(self.hide)
            widget.tk.call("bind", listbox, "<Motion>", f"+{callback} %y %X %Y")
            widget.tk.call("bind", listbox, "<Leave>", f"+{hide}")
            widget.tk.call("bind", listbox, "<ButtonPress>", f"+{hide}")
        except tk.TclError:
            pass


class RandomizerEditor(ttk.Frame):
    def __init__(self, parent, launcher, root, help_options):
        super().__init__(parent)
        self.launcher, self.root = launcher, root
        self.process = None
        self.status_file = None
        self.settings = {}
        self.setting_widgets = {}
        self.scroll_pages = []
        self.hover_help = HoverHelp(self)
        self.preset_path = root / "build/dandori-preset.json"
        try:
            preset = (validate(json.loads(self.preset_path.read_text(encoding="utf-8")))
                      if self.preset_path.exists() else DEFAULTS | AP_SAFE_OVERRIDES)
        except (OSError, ValueError):
            preset = DEFAULTS | AP_SAFE_OVERRIDES
        style = ttk.Style(self)
        style.configure("Randomizer.TNotebook", background="#131b24", borderwidth=0,
                        bordercolor="#131b24", lightcolor="#131b24", darkcolor="#131b24",
                        tabmargins=(0, 0, 0, 4))
        style.configure("Randomizer.TNotebook.Tab", background="#1a2532", foreground="#8ea2b8",
                        padding=(14, 8), font=("Segoe UI", 9, "bold"), borderwidth=0,
                        bordercolor="#131b24", lightcolor="#1a2532", darkcolor="#1a2532",
                        focuscolor="#1a2532")
        style.map("Randomizer.TNotebook.Tab",
                  background=[("selected", "#1f3229"), ("active", "#233345")],
                  foreground=[("selected", "#a7e05a"), ("active", "#edf3f8")],
                  lightcolor=[("selected", "#1f3229"), ("active", "#233345")],
                  darkcolor=[("selected", "#1f3229"), ("active", "#233345")])
        self.tabs = ttk.Notebook(self, style="Randomizer.TNotebook")
        self.tabs.pack(fill="both", expand=True)
        self.ap_widgets = {}
        ap_fields = {key: (label, choices) for key, label, choices in AP_FIELDS}
        rendered_ap, rendered_settings = set(), set()

        def add_ap(parent, keys):
            for row, key in enumerate(keys):
                if key in rendered_ap:
                    raise ValueError(f"Ajuste AP repetido: {key}")
                rendered_ap.add(key)
                label, choices = ap_fields[key]
                var = launcher.variable(key, choices is None)
                info = help_options.get(key, (label, "", {}))
                details = info[2]
                desc = (lambda v=var, d=details, fallback=info[1]: d.get(v.get(), fallback)) if details else info[1]
                self.ap_widgets[key] = self.control(parent, row, label, var, choices, desc, choice_details=details)

        settings = {key: (label, default, description) for entries in GROUPS.values()
                    for key, label, default, description in entries}
        for key, (_, default, _) in settings.items():
            self.settings[key] = (tk.BooleanVar(value=preset[key]) if type(default) is bool
                                  else tk.StringVar(value=json.dumps(preset[key]) if type(default) is dict else str(preset[key])))

        def add_settings(parent, keys):
            for row, key in enumerate(keys):
                if key in rendered_settings:
                    raise ValueError(f"Ajuste de mapa repetido: {key}")
                rendered_settings.add(key)
                label, default, description = settings[key]
                if key == "creatureWeights":
                    ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=4)
                    button = ttk.Button(parent, text="Editar pesos…", command=self.edit_weights)
                    button.grid(row=row, column=1, sticky="e", pady=4)
                    self.hover_help.attach(button, description)
                    self.setting_widgets[key] = [button]
                    continue
                choices = ("even", "lowWeighted") if key == "randIntFunction" else None
                def explain(k=key, text=description):
                    values = {name: var.get() for name, var in self.settings.items()}
                    return availability(values).get(k, text)
                self.setting_widgets[key] = self.control(parent, row, label, self.settings[key], choices, explain,
                                                        boolean=type(default) is bool)

        ap = self.page("Archipelago")
        add_ap(self.section(ap, 0, "Objetivo y progreso", True),
               ("goal", "treasure_goal_percentage", "creature_activity"))
        add_ap(self.section(ap, 1, "Áreas y accesos", True),
               ("area_scope", "area_unlocks", "include_caves", "individual_cave_keys"))
        add_ap(self.section(ap, 2, "Distribución de objetos", True),
               ("pass_placement", "key_placement", "story_placement", "token_placement"))
        add_ap(self.section(ap, 3, "Contenido de historia", True),
               ("onion_logic", "flarlic_logic", "rescue_logic", "oatchi_logic", "include_night",
                "surface_treasures", "include_olimar", "include_command_post", "creaturesanity"))
        ttk.Label(ap, text="Los checks se incluyen automáticamente según los ajustes del mapa.",
                  style="Muted.TLabel", wraplength=520).grid(row=4, column=0, sticky="w", pady=6)

        creatures = self.page("Criaturas")
        add_settings(self.section(creatures, 0, "Aleatorización de criaturas", True),
                     ("randCreatures", "retainNonBosses", "retainBosses", "allBosses",
                      "retainWildPikmin", "noOverworldSnowfake"))
        add_settings(self.section(creatures, 1, "Cantidades"),
                     ("randGenerateNums", "randGenerateNumLimit",
                      "randBossGenerateNums", "randBossGenerateNumLimit"))
        add_settings(self.section(creatures, 2, "Caídas de enemigos"),
                     ("randEnemyDrops", "allCreaturesDrop", "creatureDropChance",
                      "bossesCanDrop", "bossDropChance"))
        add_settings(self.section(creatures, 3, "Generadores (Spawners)"),
                     ("retainSpawners", "asInfiniteChance", "asLimit", "asIntervalLimit"))

        treasures = self.page("Tesoros")
        add_settings(treasures, ("randTreasures",))

        objects = self.page("Objetos")
        add_settings(self.section(objects, 0, "Objetos y caídas", True),
                     ("randObjects", "forceCaves", "objectsLfL", "hazardsLfL", "excludeGates",
                      "gatesDrop", "randObjectDrops", "allObjectsDrop", "objectDropChance",
                      "objectsKeepGenerateNum", "randMaterialPiles"))
        add_settings(self.section(objects, 1, "Portales"), ("randPortals", "randOverworldOnly", "randDisabled", "retainExits"))
        add_settings(self.section(objects, 2, "Cebollas y Flarlic"),
                     ("randStartingOnion", "randAllOnions", "startingFlarlics", "retainOSTOnions"))

        general = self.page("General")
        add_settings(general, tuple(entry[0] for entry in GROUPS["General"]))
        add_settings(self.section(general, 6, "Estadísticas y pesos"),
                     tuple(entry[0] for entry in GROUPS["Estadísticas"]))
        hidden_ap = {"exploration_checks", "wild_pikmin_checks", "dandori_preset"}
        if rendered_ap != set(ap_fields) - hidden_ap or rendered_settings != set(settings):
            raise ValueError("Faltan ajustes en la interfaz de categorías.")
        self.dependency_message = tk.StringVar()
        ttk.Label(self, textvariable=self.dependency_message, style="Muted.TLabel", wraplength=700).pack(
            anchor="w", pady=(4, 0), before=self.tabs)
        for var in self.settings.values():
            var.trace_add("write", lambda *_: self.refresh_dependencies())
        for key in ("onion_logic", "flarlic_logic", "rescue_logic", "oatchi_logic", "include_night",
                    "surface_treasures", "goal", "include_caves"):
            launcher.variable(key, key != "goal").trace_add("write", lambda *_: self.refresh_dependencies())
        self.refresh_dependencies()
        for page, canvas in self.scroll_pages:
            self.bind_page_wheel(page, canvas)
        actions = ttk.Frame(self)
        actions.pack(fill="x", pady=(10, 0))
        for text, command in (("Perfil AP equilibrado", self.apply_ap_profile),
                              ("Caótico", lambda: self.apply_preset(DEFAULTS | CHAOS_OVERRIDES)),
                              ("Vanilla", lambda: self.apply_preset(DEFAULTS | VANILLA_OVERRIDES))):
            ttk.Button(actions, text=text, command=command).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Exportar YAML", style="Primary.TButton",
                   command=self.launcher.export_yaml).pack(side="right", padx=(6, 0))
        slot_box = ttk.Frame(actions)
        slot_box.pack(side="right", padx=(10, 4))
        ttk.Label(slot_box, text="Nombre del slot:", style="Muted.TLabel").pack(side="left", padx=(0, 6))
        ttk.Entry(slot_box, textvariable=self.launcher.variable("name"), width=18).pack(side="left")
        for text, command in (("De sala AP", self.load_slot),
                              ("Exportar preset", self.export_preset),
                              ("Importar preset", self.import_preset)):
            ttk.Button(actions, text=text, command=command).pack(side="right", padx=(6, 0))

    def page(self, title):
        page = ttk.Frame(self.tabs)
        self.tabs.add(page, text=title)
        canvas = tk.Canvas(page, background="#131b24", highlightthickness=0, yscrollincrement=24)
        self.scroll_pages.append((page, canvas))
        scroll = ttk.Scrollbar(page, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        body = ttk.Frame(canvas, padding=12)
        item = canvas.create_window((0, 0), window=body, anchor="nw")
        body.columnconfigure(1, weight=1)
        body.bind("<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(item, width=e.width))
        return body

    def bind_page_wheel(self, page, canvas):
        # Bind each control so scrolling works even before it receives focus.
        # Leave the combobox popup listboxes to Tk.
        remainder = 0

        def scroll(event):
            nonlocal remainder
            if getattr(event, "num", None) in (4, 5):
                steps = 1 if event.num == 4 else -1
            elif sys.platform == "darwin":
                steps = int(event.delta)
            else:
                remainder += event.delta
                steps = int(remainder / 120)
                remainder -= steps * 120
            if steps:
                canvas.yview_scroll(-steps * 3, "units")
            return "break"

        def bind_widget(widget):
            for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                widget.bind(event, scroll, add="+")
            if isinstance(widget, ttk.Combobox):
                return
            for child in widget.winfo_children():
                bind_widget(child)

        bind_widget(page)

    def section(self, parent, row, title, expanded=False):
        frame = ttk.Frame(parent)
        frame.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        frame.columnconfigure(0, weight=1)
        body = ttk.Frame(frame, padding=(10, 4))
        body.columnconfigure(1, weight=1)
        body.grid(row=1, column=0, sticky="ew")
        state = tk.BooleanVar(value=expanded)
        button = ttk.Button(frame)
        button.grid(row=0, column=0, sticky="ew")
        def refresh():
            button.configure(text=("▾  " if state.get() else "▸  ") + title)
            if state.get():
                body.grid()
            else:
                body.grid_remove()
        def toggle():
            state.set(not state.get())
            refresh()
        button.configure(command=toggle)
        refresh()
        return body

    def control(self, parent, row, label, var, choices, description, boolean=False, choice_details=None):
        if boolean or isinstance(var, tk.BooleanVar):
            widgets = [ttk.Checkbutton(parent, text=label, variable=var)]
            widgets[0].grid(row=row, column=0, columnspan=2, sticky="w", pady=4)
        else:
            name = ttk.Label(parent, text=label)
            name.grid(row=row, column=0, sticky="w", pady=4)
            control = (ttk.Combobox(parent, textvariable=var, values=tuple(choices), state="readonly", width=20)
                       if choices else ttk.Entry(parent, textvariable=var, width=10))
            control.grid(row=row, column=1, sticky="e", pady=4)
            widgets = [name, control]
        for widget in widgets:
            self.hover_help.attach(widget, description)
        if choices and not boolean:
            fallback = label + " cambia este ajuste."
            if not choice_details:
                fallback = description() if callable(description) else description
            self.hover_help.attach_choices(control, choices, choice_details or {}, fallback)
        return widgets

    def refresh_dependencies(self):
        values = {}
        for key, var in self.settings.items():
            try:
                values[key] = var.get()
            except tk.TclError:
                values[key] = DEFAULTS[key]
        inactive = availability(values)
        for key, widgets in self.setting_widgets.items():
            for widget in widgets:
                if isinstance(widget, (ttk.Checkbutton, ttk.Entry, ttk.Combobox)):
                    widget.state(["disabled"] if key in inactive else ["!disabled"])
        goal = self.launcher.variable("goal").get()
        for key, required in (("flarlic_logic", goal == "expand_field"),
                              ("rescue_logic", self.launcher.variable("include_night", True).get())):
            if required and not self.launcher.variable(key, True).get():
                self.launcher.variable(key, True).set(True)
        story_active = any(self.launcher.variable(key, True).get() for key in
                           ("onion_logic", "flarlic_logic", "rescue_logic", "oatchi_logic"))
        ap_disabled = {
            "treasure_goal_percentage": goal != "treasure_hunt",
            "individual_cave_keys": not self.launcher.variable("include_caves", True).get(),
            "flarlic_logic": goal == "expand_field",
            "rescue_logic": self.launcher.variable("include_night", True).get(),
            "key_placement": not self.launcher.variable("include_caves", True).get(),
            "story_placement": not story_active,
            "token_placement": goal != "treasure_hunt",
        }
        for key, disabled in ap_disabled.items():
            for widget in self.ap_widgets.get(key, ()):
                if isinstance(widget, (ttk.Checkbutton, ttk.Entry, ttk.Combobox)):
                    widget.state(["disabled"] if disabled else ["!disabled"])
        messages = warnings(values, story_active)
        if values.get("randCreatures"):
            if not values.get("retainNonBosses"):
                messages.append("Comunes pueden convertirse en jefes (activa Separar enemigos comunes para evitarlo).")
            if values.get("randGenerateNums"):
                messages.append(f"Cantidades aleatorias activas (límite {values.get('randGenerateNumLimit', 1)}).")
            if values.get("randBossGenerateNums"):
                messages.append(f"Jefes pueden multiplicarse (límite {values.get('randBossGenerateNumLimit', 1)}).")
        self.dependency_message.set("  ·  ".join(messages) if messages else
                                    "Configuración equilibrada y lista para generar.")

    def collect(self):
        values = {key: var.get() for key, var in self.settings.items()}
        inactive = availability(values)
        for key in inactive:
            values[key] = DEFAULTS[key]
        values = {key: int(value) if type(DEFAULTS[key]) is int else
                  json.loads(value) if type(DEFAULTS[key]) is dict else value for key, value in values.items()}
        return prepare_settings(validate(values), DEFAULTS)

    def apply_ap_profile(self):
        self.apply_preset(DEFAULTS | AP_SAFE_OVERRIDES)

    def edit_weights(self):
        try:
            weights = json.loads(self.settings["creatureWeights"].get())
            prepare_settings(DEFAULTS | {"creatureWeights": weights}, DEFAULTS)
        except (ValueError, TypeError) as exc:
            messagebox.showerror("Pesos", str(exc))
            return
        window = tk.Toplevel(self)
        window.title("Pesos de criaturas")
        window.transient(self.winfo_toplevel())
        window.geometry("460x480")
        ttk.Label(window, text="Peso 0 excluye la criatura. El valor inicial es 1.").pack(anchor="w", padx=12, pady=10)
        tree = ttk.Treeview(window, columns=("weight",), show="tree headings", selectmode="browse")
        tree.heading("#0", text="Criatura")
        tree.heading("weight", text="Peso")
        tree.column("#0", width=290)
        tree.column("weight", width=75, anchor="center")
        tree.pack(fill="both", expand=True, padx=12)
        for name in CREATURE_NAMES:
            tree.insert("", "end", iid=name, text=name, values=(weights.get(name, 1),))
        value = tk.StringVar(value="1")
        tree.bind("<<TreeviewSelect>>", lambda _: value.set(str(tree.item(tree.selection()[0], "values")[0]))
                  if tree.selection() else None)
        bar = ttk.Frame(window)
        bar.pack(fill="x", padx=12, pady=10)
        ttk.Spinbox(bar, from_=0, to=100, textvariable=value, width=6).pack(side="left")
        def update():
            try:
                number = int(value.get())
                if not 0 <= number <= 100 or not tree.selection():
                    raise ValueError()
                tree.item(tree.selection()[0], values=(number,))
            except ValueError:
                messagebox.showerror("Pesos", "Selecciona una criatura y un valor entre 0 y 100.", parent=window)
        ttk.Button(bar, text="Aplicar", command=update).pack(side="left", padx=5)
        ttk.Button(bar, text="Restablecer", command=lambda: [
            tree.item(name, values=(1,)) for name in CREATURE_NAMES]).pack(side="left")
        def save():
            result = {name: int(tree.item(name, "values")[0]) for name in CREATURE_NAMES
                      if int(tree.item(name, "values")[0]) != 1}
            try:
                prepare_settings(DEFAULTS | {"creatureWeights": result}, DEFAULTS)
            except ValueError as exc:
                messagebox.showerror("Pesos", str(exc), parent=window)
                return
            self.settings["creatureWeights"].set(json.dumps(result))
            window.destroy()
        ttk.Button(bar, text="Guardar", command=save).pack(side="right")
        window.grab_set()

    def save_preset(self):
        self.preset_path.parent.mkdir(parents=True, exist_ok=True)
        self.preset_path.write_text(json.dumps(self.collect(), indent=2), encoding="utf-8")

    def apply_preset(self, values):
        for key, value in validate(values).items():
            self.settings[key].set(json.dumps(value) if type(value) is dict else value)

    def import_preset(self):
        path = filedialog.askopenfilename(filetypes=(("JSON", "*.json"),))
        if path:
            try:
                self.apply_preset(json.loads(Path(path).read_text(encoding="utf-8")))
            except (OSError, ValueError) as exc:
                messagebox.showerror("Preset", str(exc))

    def export_preset(self):
        try:
            values = self.collect()
            path = filedialog.asksaveasfilename(defaultextension=".json", initialfile="Pikmin4APPreset.json")
            if path:
                Path(path).write_text(json.dumps(values, indent=2), encoding="utf-8")
        except (OSError, ValueError) as exc:
            messagebox.showerror("Preset", str(exc))

    def load_slot(self):
        bridge = getattr(self.launcher, "active_bridge", None)
        try:
            if not bridge:
                raise ValueError("Conecta una sala AP primero.")
            self.apply_preset(json.loads((bridge / "dandori-slot-preset.json").read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            messagebox.showerror("Configuración de sala", str(exc))
