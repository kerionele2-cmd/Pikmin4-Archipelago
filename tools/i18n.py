"""Lightweight bilingual (EN / ES) localization with OS locale auto-detection."""

from __future__ import annotations

import locale
import os

SUPPORTED_LANGS = ("en", "es")
LANG_CHOICES = ("auto", "en", "es")


def detect_system_lang() -> str:
    """Return 'es' for Spanish-speaking OS locales, otherwise default to 'en'."""
    override = os.environ.get("P4AP_LANG", "").strip().lower()
    if override:
        return "es" if override.startswith("es") else "en"
    candidates = [
        os.environ.get("LC_ALL", ""),
        os.environ.get("LC_MESSAGES", ""),
        os.environ.get("LANG", ""),
    ]
    try:
        loc = locale.getlocale()
        if loc and loc[0]:
            candidates.append(loc[0])
    except (ValueError, TypeError):
        pass
    try:
        if os.name == "nt":
            import ctypes
            lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            # Primary language ID 0x0A is Spanish (LANG_SPANISH).
            if (lang_id & 0x3FF) == 0x0A:
                return "es"
            return "en"
    except Exception:
        pass
    for raw in candidates:
        code = str(raw or "").strip().lower()
        if code.startswith("es"):
            return "es"
    return "en"


def resolve_lang(setting: str | None) -> str:
    """Resolve user config ('auto', 'en', 'es') to 'en' or 'es'."""
    val = str(setting or "auto").strip().lower()
    if val in SUPPORTED_LANGS:
        return val
    return detect_system_lang()


AREA_NAMES = {
    "es": {
        "AREA001": "Patio soleado",
        "AREA002": "Jardín de recreo",
        "AREA003": "Orillas serenas",
        "AREA004": "Refugio del héroe",
        "AREA006": "Hogar del gigante",
        "AREA010": "Matorral primordial",
    },
    "en": {
        "AREA001": "Sun-Speckled Terrace",
        "AREA002": "Blossoming Arcadia",
        "AREA003": "Serene Shores",
        "AREA004": "Hero's Hideaway",
        "AREA006": "Giant's Hearth",
        "AREA010": "Primordial Thicket",
    },
}

STRINGS = {
    "en": {
        "nav_play": "Play",
        "nav_options": "Options",
        "nav_tracker": "Tracker",
        "nav_games": "Games",
        "nav_settings": "Settings",
        "nav_log": "Log",
        "tab_list": "List",
        "tab_map": "Map",
        "metric_locations": "LOCATIONS",
        "metric_progress": "PROGRESS",
        "metric_goal": "GOAL",
        "mark_done": "Mark location done",
        "search": "Search",
        "all_categories": "All categories",
        "all_areas": "All areas",
        "filter_all": "All",
        "filter_pending": "Pending",
        "filter_accessible": "Accessible",
        "filter_blocked": "Blocked",
        "filter_done": "Completed",
        "map_label": "Map:",
        "map_fit": "Fit",
        "map_follow": "Follow zone",
        "map_legend": "● Accessible  ● Blocked  ● Done",
        "map_hint": "Hover a dot or click to select it.",
        "map_empty": "Connect a game to view the map.",
        "map_no_coords": "No coordinates for current filter.",
        "inv_title": "RECEIVED ITEMS",
        "state_accessible": "Accessible",
        "state_blocked": "Blocked",
        "state_done": "Done",
        "missing_prefix": "Missing",
        "selected_prefix": "Selected: ",
        "lang_label": "Language",
        "lang_auto": "Auto (System)",
        "lang_en": "English",
        "lang_es": "Español",
        "lang_restart_note": "Restart the launcher after changing language to apply all labels.",
        "cave_floor": "Cave {num} · Floor {floor}",
        "map_stats": "{acc} acc · {blk} blk · {done} done",
        "goal_complete": "Complete",
        "goal_in_progress": "In progress",
        "goal_summary_empty": "Connect a game to view progress.",
        "flarlic_badge": "Flarlic {cur}/8 · Cap {cap}",
    },
    "es": {
        "nav_play": "Jugar",
        "nav_options": "Opciones",
        "nav_tracker": "Tracker",
        "nav_games": "Partidas",
        "nav_settings": "Ajustes",
        "nav_log": "Registro",
        "tab_list": "Lista",
        "tab_map": "Mapa",
        "metric_locations": "UBICACIONES",
        "metric_progress": "PROGRESO",
        "metric_goal": "OBJETIVO",
        "mark_done": "Marcar ubicación como hecha",
        "search": "Buscar",
        "all_categories": "Todas las categorías",
        "all_areas": "Todas las zonas",
        "filter_all": "Todas",
        "filter_pending": "Pendientes",
        "filter_accessible": "Accesibles",
        "filter_blocked": "Bloqueadas",
        "filter_done": "Completadas",
        "map_label": "Mapa:",
        "map_fit": "Ajustar",
        "map_follow": "Seguir zona",
        "map_legend": "● Accesible  ● Bloqueada  ● Hecha",
        "map_hint": "Pasa el cursor por un punto o haz clic para seleccionarlo.",
        "map_empty": "Conecta una partida para ver el mapa.",
        "map_no_coords": "Sin coordenadas para el filtro actual.",
        "inv_title": "OBJETOS RECIBIDOS",
        "state_accessible": "Accesible",
        "state_blocked": "Bloqueada",
        "state_done": "Hecha",
        "missing_prefix": "Falta",
        "selected_prefix": "Seleccionada: ",
        "lang_label": "Idioma",
        "lang_auto": "Automático (Sistema)",
        "lang_en": "English",
        "lang_es": "Español",
        "lang_restart_note": "Reinicia el lanzador al cambiar el idioma para aplicar todas las etiquetas.",
        "cave_floor": "Cueva {num} · Piso {floor}",
        "map_stats": "{acc} acc · {blk} bloq · {done} hechas",
        "goal_complete": "Completo",
        "goal_in_progress": "En curso",
        "goal_summary_empty": "Conecta una partida para ver el progreso.",
        "flarlic_badge": "Flarlic {cur}/8 · Cap {cap}",
    },
}


def tr(key: str, lang: str = "en", **kwargs) -> str:
    """Translate a UI key to 'en' or 'es', formatting optional placeholders."""
    table = STRINGS.get(lang, STRINGS["en"])
    template = table.get(key, STRINGS["en"].get(key, key))
    return template.format(**kwargs) if kwargs else template
