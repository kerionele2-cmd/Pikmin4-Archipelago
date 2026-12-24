"""Combined Pikmin 4 AP randomizer and world settings editor."""
import json
from pathlib import Path
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from tools.dandori_preset import DEFAULTS, GROUPS, validate


AP_FIELDS = (
    ("creature_activity", "Actividad de criaturas", ("easy", "normal", "hard")),
    ("area_scope", "Áreas", ("first_two", "first_three", "all_areas")),
    ("goal", "Objetivo", ("treasure_hunt", "unlock_areas", "expand_field", "rescue_olimar")),
    ("treasure_goal_percentage", "Porcentaje de tesoros", range(10, 101)),
    ("pass_placement", "Ubicación de pases", ("anywhere", "local", "other")),
    ("key_placement", "Ubicación de llaves", ("anywhere", "local", "other")),
    ("story_placement", "Objetos de historia", ("anywhere", "local", "other")),
    ("token_placement", "Treasure Token", ("anywhere", "local", "other")),
    ("area_unlocks", "Acceso a áreas", ("individual", "progressive")),
    ("include_caves", "Incluir cuevas", None),
    ("individual_cave_keys", "Llaves individuales", None),
    ("onion_logic", "Cebollas", None),
    ("flarlic_logic", "Flarlic", None),
    ("rescue_logic", "Rescates", None),
    ("oatchi_logic", "Habilidades de Oatchi", None),
    ("include_night", "Expediciones nocturnas", None),
    ("surface_treasures", "Tesoros de superficie", None),
    ("include_olimar", "Incluir Olimar", None),
    ("include_command_post", "Puesto de rescate", None),
    ("creaturesanity", "Creaturesanity", None),
    ("exploration_checks", "Exploración", None),
    ("wild_pikmin_checks", "Pikmin salvajes", None),
    ("dandori_preset", "Incluir configuración del generador en YAML", None),
)


CHECK_FIELDS = (
    ("encounter_checks", "Encuentros de criaturas"),
    ("breakable_checks", "Objetos rompibles y pilas"),
    ("mechanism_checks", "Mecanismos y rutas"),
    ("discovery_checks", "Entorno y bases"),
)


def open_dialog(parent, root, python, slot_preset=None, ap_variables=None, on_save=None):
    preset_path = root / "build/dandori-preset.json"
    try:
        values = validate(json.loads(preset_path.read_text(encoding="utf-8"))) if preset_path.exists() else dict(DEFAULTS)
    except (OSError, ValueError):
        values = dict(DEFAULTS)
    window = tk.Toplevel(parent)
    window.title("Pikmin 4 AP Randomizer")
    window.configure(background=ttk.Style().lookup("TFrame", "background") or "#182635")
    window.geometry("760x580")
    window.transient(parent)
    window.columnconfigure(0, weight=1)
    window.rowconfigure(1, weight=1)
    ttk.Label(window, text="Pikmin 4 AP Randomizer", font=("Segoe UI", 15, "bold")).grid(
        row=0, column=0, sticky="w", padx=14, pady=10)
    tabs = ttk.Notebook(window)
    tabs.grid(row=1, column=0, sticky="nsew", padx=14)
    help_text = tk.StringVar(value="Selecciona una opción para ver su descripción.")
    variables = {}
    pending_ap = {}
    process = None
    if ap_variables:
        page = ttk.Frame(tabs, padding=14)
        tabs.add(page, text="Archipelago")
        page.columnconfigure(1, weight=1)
        for row, (key, label, choices) in enumerate(AP_FIELDS):
            if key not in ap_variables:
                continue
            original = ap_variables[key]
            variable = tk.BooleanVar(value=original.get()) if choices is None else tk.StringVar(value=original.get())
            pending_ap[key] = variable
            if choices is None:
                ttk.Checkbutton(page, text=label, variable=variable).grid(row=row, column=0, columnspan=2,
                                                                         sticky="w", pady=3)
            else:
                ttk.Label(page, text=label).grid(row=row, column=0, sticky="w", pady=3)
                ttk.Combobox(page, textvariable=variable, values=tuple(choices), state="readonly", width=20).grid(
                    row=row, column=1, sticky="e", padx=8, pady=3)
    for group, entries in GROUPS.items():
        page = ttk.Frame(tabs)
        tabs.add(page, text=group)
        canvas = tk.Canvas(page, highlightthickness=0)
        scrollbar = ttk.Scrollbar(page, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        body = ttk.Frame(canvas, padding=10)
        item = canvas.create_window((0, 0), window=body, anchor="nw")
        body.bind("<Configure>", lambda e, c=canvas: c.configure(scrollregion=c.bbox("all")))
        canvas.bind("<Configure>", lambda e, c=canvas, i=item: c.itemconfigure(i, width=e.width))
        body.columnconfigure(0, weight=1)
        for row, (key, label, default, description) in enumerate(entries):
            variable = (tk.BooleanVar(value=values[key]) if type(default) is bool else
                        tk.StringVar(value=json.dumps(values[key]) if type(default) is dict else str(values[key])))
            variables[key] = variable
            if type(default) is bool:
                control = ttk.Checkbutton(body, text=label, variable=variable)
                control.grid(row=row, column=0, columnspan=2, sticky="w", pady=4)
            else:
                name = ttk.Label(body, text=label)
                name.grid(row=row, column=0, sticky="w", pady=4)
                name.bind("<Enter>", lambda _, d=description: help_text.set(d))
                control = (ttk.Combobox(body, textvariable=variable, values=("even", "lowWeighted"),
                                        state="readonly", width=16) if key == "randIntFunction"
                           else ttk.Entry(body, textvariable=variable, width=10))
                control.grid(row=row, column=1, sticky="e", padx=8)
            control.bind("<Enter>", lambda _, d=description: help_text.set(d))
            control.bind("<FocusIn>", lambda _, d=description: help_text.set(d))
    ttk.Label(window, textvariable=help_text, wraplength=700).grid(row=2, column=0, sticky="w", padx=14, pady=8)
    ttk.Label(window, text="El generador de mapas funciona por separado. Sus cambios físicos aún no se cargan en Pluckomp.",
              wraplength=700).grid(row=3, column=0, sticky="w", padx=14, pady=4)
    buttons = ttk.Frame(window, padding=12)
    buttons.grid(row=4, column=0, sticky="ew")

    def collect():
        result = {}
        for key, variable in variables.items():
            value = variable.get()
            result[key] = (int(value) if type(DEFAULTS[key]) is int else
                           json.loads(value) if type(DEFAULTS[key]) is dict else value)
        return validate(result)

    def save():
        result = collect()
        preset_path.parent.mkdir(parents=True, exist_ok=True)
        preset_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        if "goal" in pending_ap and pending_ap["goal"].get() == "expand_field":
            pending_ap["flarlic_logic"].set(True)
        for key, variable in pending_ap.items():
            ap_variables[key].set(variable.get())
        if on_save and not on_save():
            raise ValueError("No se pudo guardar la configuración AP.")
        return result

    def load(path=None):
        path = path or filedialog.askopenfilename(parent=window, filetypes=(("JSON", "*.json"), ("Todos", "*.*")))
        if not path:
            return
        try:
            loaded = validate(json.loads(Path(path).read_text(encoding="utf-8")))
            for key, value in loaded.items():
                variables[key].set(value)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Preset", str(exc), parent=window)

    def export():
        try:
            result = save()
            path = filedialog.asksaveasfilename(parent=window, defaultextension=".json",
                    initialfile="Pikmin4APPreset.json")
            if path:
                Path(path).write_text(json.dumps(result, indent=2), encoding="utf-8")
        except (OSError, ValueError) as exc:
            messagebox.showerror("Preset", str(exc), parent=window)

    def persist():
        try:
            save()
            window.destroy()
        except (OSError, ValueError) as exc:
            messagebox.showerror("Preset", str(exc), parent=window)

    def launch():
        nonlocal process
        if process and process.poll() is None:
            return
        try:
            save()
            log_path = root / "build/dandori-runner.log"
            with log_path.open("a", encoding="utf-8") as log:
                process = subprocess.Popen([python, str(root / "tools/dandori_runner.py"), "--launch", str(preset_path)],
                                           stdout=log, stderr=subprocess.STDOUT,
                                           creationflags=subprocess.CREATE_NO_WINDOW)
            messagebox.showinfo("Generador de mapas", "Configura las rutas de archivos extraídos en el generador antes de pulsar Generar cambios. El registro está en build/dandori-runner.log.",
                                parent=window)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Generador de mapas", str(exc), parent=window)

    for label, command in (("Importar", lambda: load()), ("Exportar", export), ("Guardar", persist), ("Abrir generador", launch)):
        ttk.Button(buttons, text=label, command=command).pack(side="left", padx=4)
    if slot_preset and Path(slot_preset).is_file():
        ttk.Button(buttons, text="Cargar de sala AP", command=lambda: load(slot_preset)).pack(side="left", padx=4)
    return window
