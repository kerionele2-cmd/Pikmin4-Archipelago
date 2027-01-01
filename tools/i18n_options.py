"""Bilingual (EN / ES) metadata for the Option Creator (AP + Dandori options)."""

from __future__ import annotations

UI_TEXT = {
    "en": {
        "preset_balanced": "Balanced AP",
        "preset_chaos": "Chaos",
        "preset_vanilla": "Vanilla",
        "preset_reset": "Reset",
        "search_ph": "Filter options…",
        "matches_fmt": "{n} shown",
        "btn_import": "Import JSON",
        "btn_export": "Export JSON",
        "btn_from_room": "From AP room",
        "btn_export_yaml": "Export YAML",
        "lbl_slot": "Slot:",
        "summary_ok": "Balanced configuration ready to export.",
        "summary_goal": "Goal",
        "summary_areas": "Areas",
        "summary_caves": "Caves",
        "summary_red": "Red Onion",
        "summary_onions": "Onions",
        "summary_all": "All",
        "summary_no_red": "No Red",
        "summary_local": "Local",
        "summary_dandori": "Dandori",
        "summary_on": "ON",
        "summary_off": "OFF",
        "summary_rand": "Rand",
        "summary_start": "Start",
        "weights_edit": "Edit weights…",
        "weights_title": "Creature Weights",
        "weights_hint": "Weight 0 excludes a creature. Default weight is 1.",
        "weights_col_creature": "Creature",
        "weights_col_weight": "Weight",
        "weights_apply": "Apply",
        "weights_reset": "Reset all",
        "weights_save": "Save",
        "weights_err_title": "Weights",
        "weights_err_range": "Select a creature and enter a value between 0 and 100.",
        "preset_err_title": "Preset",
        "room_err_title": "Room preset",
        "room_need_conn": "Connect to an AP room first.",
        "warn_common_boss": "Common enemies can become bosses (enable Separate common enemies to prevent it).",
        "warn_rand_qty": "Random spawn counts active (limit {n}).",
        "warn_boss_qty": "Bosses can multiply (limit {n}).",
        "warn_portals": "Random portals can break AP logic routes.",
        "warn_disabled": "Shuffling allowed cave Pikmin can softlock routes.",
        "warn_force_caves": "Forced cave object changes can softlock routes.",
        "warn_gates_drop": "Gate drops may cause generator glitches.",
        "warn_starting": "Random starting Onions or Flarlic may conflict with AP progression.",
        "all_options_empty": "No options match your search filter.",
        "cat_header_count": "{n} options",
        "badge_experimental": "EXP",
        "badge_logic_only": "LOGIC ONLY",
        "badge_partial": "PARTIAL",
        "badge_wip": "WIP",
        "badge_new": "NEW",
        "badge_dandori": "DANDORI",
        "badge_local": "LOCAL",
        "badge_legend": "Badges:  NEW = recently added  ·  PARTIAL = limited in-game hook  ·  LOGIC ONLY = YAML/Tracker only (not enforced in-game yet)",
        "dandori_maps_notice": "Built-in pure-Python patcher (no Node.js or external tools needed). Applies creature swaps, spawn counts, stat multipliers, shop prices, onions, and tutorial skips. Drops/portals/hazards/object swaps are not yet ported.",
        "qol_local_notice": "Local convenience settings saved on this PC (config.local.json). They take effect when you launch the game — no YAML regeneration required and no impact on multiworld logic.",
        "auto_note": "Note: map-based checks are synced automatically with your YAML on generation.",
    },
    "es": {
        "preset_balanced": "AP Equilibrado",
        "preset_chaos": "Caótico",
        "preset_vanilla": "Vanilla",
        "preset_reset": "Restablecer",
        "search_ph": "Filtrar opciones…",
        "matches_fmt": "{n} visibles",
        "btn_import": "Importar JSON",
        "btn_export": "Exportar JSON",
        "btn_from_room": "De sala AP",
        "btn_export_yaml": "Exportar YAML",
        "lbl_slot": "Slot:",
        "summary_ok": "Configuración equilibrada y lista para exportar.",
        "summary_goal": "Meta",
        "summary_areas": "Áreas",
        "summary_caves": "Cuevas",
        "summary_red": "Cebolla roja",
        "summary_onions": "Cebollas",
        "summary_all": "Todas",
        "summary_no_red": "Sin roja",
        "summary_local": "Local",
        "summary_dandori": "Dandori",
        "summary_on": "SÍ",
        "summary_off": "NO",
        "summary_rand": "Rand",
        "summary_start": "Inicial",
        "weights_edit": "Editar pesos…",
        "weights_title": "Pesos de criaturas",
        "weights_hint": "Peso 0 excluye la criatura. El valor inicial es 1.",
        "weights_col_creature": "Criatura",
        "weights_col_weight": "Peso",
        "weights_apply": "Aplicar",
        "weights_reset": "Restablecer",
        "weights_save": "Guardar",
        "weights_err_title": "Pesos",
        "weights_err_range": "Selecciona una criatura y un valor entre 0 y 100.",
        "preset_err_title": "Preset",
        "room_err_title": "Configuración de sala",
        "room_need_conn": "Conecta una sala AP primero.",
        "warn_common_boss": "Comunes pueden convertirse en jefes (activa Separar enemigos comunes).",
        "warn_rand_qty": "Cantidades aleatorias activas (límite {n}).",
        "warn_boss_qty": "Jefes pueden multiplicarse (límite {n}).",
        "warn_portals": "Los portales aleatorios pueden romper la lógica AP.",
        "warn_disabled": "Cambiar Pikmin permitidos en cuevas puede bloquear rutas.",
        "warn_force_caves": "Cambios forzados en cuevas pueden bloquear rutas.",
        "warn_gates_drop": "Las caídas de puertas pueden causar fallos del generador.",
        "warn_starting": "Cebollas o Flarlic iniciales aleatorios pueden chocar con la progresión AP.",
        "all_options_empty": "Ninguna opción coincide con tu búsqueda.",
        "cat_header_count": "{n} opciones",
        "badge_experimental": "EXP",
        "badge_logic_only": "SOLO LÓGICA",
        "badge_partial": "PARCIAL",
        "badge_wip": "WIP",
        "badge_new": "NUEVO",
        "badge_dandori": "DANDORI",
        "badge_local": "LOCAL",
        "badge_legend": "Etiquetas:  NUEVO = reciente  ·  PARCIAL = efecto in-game limitado  ·  SOLO LÓGICA = solo YAML/Tracker (sin efecto in-game aún)",
        "dandori_maps_notice": "Parcheador puro en Python integrado (sin Node.js ni herramientas externas). Aplica intercambio de criaturas, cantidades, multiplicadores, tienda, cebollas y omisión de tutoriales. Drops/portales/objetos aún no están portados.",
        "qol_local_notice": "Ajustes locales guardados en este PC (config.local.json). Se aplican al iniciar el juego sin regenerar tu YAML ni afectar la lógica multiworld.",
        "auto_note": "Nota: los checks de mapa se sincronizan automáticamente con tu YAML al generar.",
    },
}

# (id, glyph, en_title, es_title, en_subtitle, es_subtitle)
CATEGORIES = (
    ("goal", "★", "Goal & Difficulty", "Objetivo y dificultad",
     "Win condition, percentages, and enemy aggression.", "Condición de victoria, porcentajes y agresividad."),
    ("areas", "⌖", "Areas & Access", "Áreas y accesos",
     "Choose regions, cave keys, Olimar, and night expeditions.", "Elige regiones, llaves de cuevas, Olimar y noche."),
    ("pikmin", "✿", "Pikmin & Story", "Pikmin e historia",
     "Onions, Red Onion shuffle, Flarlic, rescues, and Oatchi.", "Cebollas, cebolla roja, Flarlic, rescates y Oatchi."),
    ("checks", "◈", "Extra Checks", "Checks extra",
     "Expand your location pool with creatures and world checks.", "Amplía el pool con criaturas y checks del mapa."),
    ("placement", "⇄", "Item Placement", "Distribución",
     "Control whether key families stay local or go multiworld.", "Controla si cada familia sale local o en otros mundos."),
    ("qol", "✦", "Quality of Life", "Calidad de vida",
     "Configurable tutorial skips, cutscenes, and fast seed drops.", "Omisión de tutoriales, cinemáticas y caída rápida de semillas."),
    ("dandori_creatures", "●", "Dandori · Creatures", "Dandori · Criaturas",
     "Randomize enemy swaps, counts, drops, and spawners.", "Aleatoriza enemigos, cantidades, caídas y generadores."),
    ("dandori_objects", "⬡", "Dandori · Objects", "Dandori · Objetos",
     "Randomize treasures, portals, objects, gates, and onions.", "Aleatoriza tesoros, portales, objetos, puertas y cebollas."),
    ("dandori_stats", "⚙", "Dandori · Stats & Misc", "Dandori · Stats y más",
     "Global drop caps, multipliers, and creature weights.", "Límites globales, multiplicadores y pesos de criaturas."),
)

AP_OPTIONS_META = {
    "goal": (
        ("Goal", "Choose how you win this Pikmin 4 Archipelago seed."),
        ("Objetivo", "Elige cómo se completa esta partida de Pikmin 4."),
        {
            "treasure_hunt": ("Treasure Hunt", "Caza de tesoros",
                              "Collect the required Treasure Tokens from your world or multiworld.",
                              "Consigue los Treasure Token requeridos en tu mundo o multiworld."),
            "unlock_areas": ("Unlock Areas", "Desbloquear áreas",
                             "Unlock the selected percentage of Area Passes to win.",
                             "Desbloquea el porcentaje elegido de pases de área para ganar."),
            "expand_field": ("Expand Field (100)", "Ampliar escuadrón (100)",
                             "Collect all 8 Flarlic items to raise your field cap from 20 to 100.",
                             "Consigue los 8 Flarlic para subir tu escuadrón de 20 a 100."),
            "rescue_olimar": ("Rescue Olimar", "Rescatar a Olimar",
                              "Rescue Captain Olimar inside Hero's Hideaway (in-game event).",
                              "Rescata al Capitán Olimar en Refugio del héroe (evento del juego)."),
            "olimar_shipwreck": ("Olimar's Shipwreck", "La odisea de Olimar",
                                 "Finish Olimar's 15-day Shipwreck Tale campaign to win.",
                                 "Completa La odisea de Olimar (15 días) para ganar."),
            "defeat_louie": ("Defeat Louie", "Derrotar a Louie",
                             "Defeat Louie (Ancient Sirehound) in Cavern for a King.",
                             "Derrota a Louie (Ancient Sirehound) en Caverna del Rey."),
        },
    ),
    "treasure_goal_percentage": (
        ("Treasure Goal %", "Percent of free slots used for Treasure Tokens (Treasure Hunt only)."),
        ("Porcentaje de tesoros", "Porcentaje de plazas libres usadas para Treasure Token."),
        {},
    ),
    "area_goal_percentage": (
        ("Area Goal %", "Percent of active Area Passes required to win (Unlock Areas only)."),
        ("Porcentaje de áreas", "Porcentaje de pases de área necesarios para ganar."),
        {},
    ),
    "creature_activity": (
        ("Creature Activity", "Adjust how aggressively enemies behave across the game."),
        ("Actividad de criaturas", "Ajusta qué tan agresivos son los enemigos."),
        {
            "easy": ("Calm", "Apacible", "Enemies stay calmer until provoked.", "Las criaturas están tranquilas hasta que las molestes."),
            "normal": ("Normal", "Normal", "Standard Pikmin 4 creature activity.", "Actividad estándar de Pikmin 4."),
            "hard": ("Fierce", "Feroz", "Enemies react faster and more aggressively.", "Las criaturas son más activas y agresivas."),
        },
    ),
    "area_scope": (
        ("Area Scope", "Select which main surface regions enter the Archipelago pool."),
        ("Áreas incluidas", "Selecciona qué regiones principales entran en la partida."),
        {
            "first_two": ("First 2", "Primeras 2", "Sun-Speckled Terrace and Blossoming Arcadia.", "Patio soleado y Jardín de recreo."),
            "first_three": ("First 3", "Primeras 3", "Adds Serene Shores to the first two areas.", "Añade Orillas serenas a las dos primeras."),
            "all_areas": ("All 6", "Las 6 áreas", "All six main areas up to Primordial Thicket.", "Las seis áreas principales hasta Matorral primordial."),
        },
    ),
    "area_unlocks": (
        ("Area Access Mode", "Choose how areas unlock after Sun-Speckled Terrace."),
        ("Acceso a áreas", "Elige cómo se desbloquean las zonas después de la primera."),
        {
            "individual": ("Individual", "Individual", "Each area has its own named pass.", "Cada área tiene su propio pase."),
            "progressive": ("Progressive", "Progresivo", "Progressive Area Passes unlock regions in order.", "Cada pase progresivo abre la siguiente área en orden."),
        },
    ),
    "area_sparklium_requirement": (
        ("Area Sparklium Requirement", "Choose whether unlocking areas also requires Pikmin 4's vanilla Sparklium amounts."),
        ("Requisito de Sparklium", "Elige si desbloquear áreas también exige el Sparklium vanilla de Pikmin 4."),
        {
            "vanilla": ("Pass + Sparklium", "Pase + Sparklium", "Requires both the AP Area Pass and the vanilla Sparklium threshold.", "Requiere tanto el Pase AP como el Sparklium vanilla."),
            "pass_only": ("Pass Only", "Solo Pase AP", "Unlocks areas using only the AP Area Pass (no Sparklium gate).", "Desbloquea zonas solo con el Pase AP (sin requisito de Sparklium)."),
        },
    ),
    "area_order": (
        ("Area Order", "Randomize the order of the six main surface areas (locked slots hide their name as a surprise)."),
        ("Orden de áreas", "Aleatoriza el orden de las seis áreas principales (las bloqueadas ocultan su nombre como sorpresa)."),
        {
            "vanilla": ("Vanilla", "Vanilla", "Standard Pikmin 4 area progression order.", "Orden estándar de Pikmin 4."),
            "shuffle_later": ("Shuffle 2-6", "Mezclar 2-6", "Keep Sun-Speckled Terrace first and shuffle the other five areas.", "Mantiene Patio soleado primero y mezcla las otras cinco áreas."),
            "shuffle_all": ("Shuffle All 6", "Mezclar las 6", "Shuffle all six areas, including the starting area.", "Mezcla las seis áreas, incluida la inicial."),
        },
    ),
    "include_caves": (
        ("Include Caves", "Add experimental cave treasure locations/checks from the catalog."),
        ("Incluir cuevas", "Añade ubicaciones experimentales de tesoros en cuevas."),
        {},
    ),
    "individual_cave_keys": (
        ("Individual Cave Keys", "Place one unique key per cave instead of a shared cave access item."),
        ("Llaves individuales", "Coloca una llave distinta por cueva en vez de un acceso común."),
        {},
    ),
    "dandori_cave_keys": (
        ("Dandori Challenge & Battle Keys",
         "Lock gray-lid Dandori Challenges (CaveSP*) and orange-lid Dandori Battles (CaveVS*) with AP keys."),
        ("Llaves de Retos y Batallas Dandori",
         "Bloquea Retos Dandori (tapa gris, CaveSP*) y Batallas Dandori (tapa naranja, CaveVS*) con llaves AP."),
        {
            "off": ("Off", "Desactivado",
                    "Unlocked in individual-key mode (uses global Cave Access otherwise).",
                    "Abiertas en modo de llaves individuales (usa Acceso a cuevas global en caso contrario)."),
            "grouped": ("Grouped (2)", "Agrupado (2)",
                        "1 Dandori Challenges Key (all gray lids) + 1 Dandori Battles Key (all orange lids).",
                        "1 llave para todos los Retos Dandori (gris) + 1 llave para todas las Batallas (naranja)."),
            "individual": ("Individual", "Individual",
                           "1 unique key per CaveSP001..CaveSP012 and CaveVS000..CaveVS005 in active areas.",
                           "1 llave única por cada CaveSP001..CaveSP012 y CaveVS000..CaveVS005 de las áreas activas."),
        },
    ),
    "include_olimar": (
        ("Olimar's Tale Treasures", "Add experimental treasure checks from Olimar's Shipwreck Tale."),
        ("Tesoros de Olimar", "Añade marcadores experimentales del relato de Olimar."),
        {},
    ),
    "include_command_post": (
        ("Rescue Command Post", "Add the three Rescue Command Post treasure locations/checks."),
        ("Puesto de rescate", "Añade las tres ubicaciones de tesoro del Puesto de rescate."),
        {},
    ),
    "include_night": (
        ("Night Expeditions", "Add night expedition checks (automatically enables Rescues)."),
        ("Expediciones nocturnas", "Añade checks nocturnos (activa Rescates automáticamente)."),
        {},
    ),
    "onion_logic": (
        ("Onion Logic", "Add Onion unlocks and require matching Pikmin types in logic."),
        ("Lógica de cebollas", "Añade cebollas y exige los tipos de Pikmin en la lógica."),
        {},
    ),
    "randomize_onions": (
        ("Randomize Pikmin Onions", "Choose how Pikmin Onions are randomized."),
        ("Randomizar cebollas Pikmin", "Elige cómo se randomizan las cebollas de Pikmin."),
        {
            "all": (
                "All",
                "Todos",
                "Shuffle all 8 Onions (including Red) into AP (5 Pikmin each; wild Pikmin removed when patching maps).",
                "Mezcla las 8 cebollas (incluida la roja) en AP (5 Pikmin c/u; quita salvajes al parchear mapas).",
            ),
            "all_except_red": (
                "All except Red",
                "Todos menos rojo",
                "Shuffle the 7 non-Red Onions into AP; Red Onion stays starting/vanilla.",
                "Mezcla las 7 cebollas no rojas en AP; la roja queda inicial/vanilla.",
            ),
            "local": (
                "Local",
                "Local",
                "No randomization: Onions stay in their vanilla in-game locations.",
                "Sin randomizar: las cebollas se quedan en sus sitios vanilla del juego.",
            ),
        },
    ),
    "randomize_red_onion": (
        ("Randomize Red Onion", "Shuffle Red Onion into AP too (5 Pikmin each; wild Pikmin removal requires map patch)."),
        ("Randomizar cebolla roja", "Mezcla también la cebolla roja en AP (5 Pikmin c/u; quitar salvajes requiere parche de mapas)."),
        {},
    ),
    "flarlic_logic": (
        ("Flarlic Logic", "Add eight Flarlic progression items (always on for Expand Field)."),
        ("Lógica de Flarlic", "Añade ocho Flarlic de progreso (obligatorio en Ampliar escuadrón)."),
        {},
    ),
    "rescue_logic": (
        ("Rescue Logic", "Add Russ, Dingo, Yonny, and Leafling rescues as AP progression."),
        ("Lógica de rescates", "Añade a Russ, Dingo, Yonny y un Leaf. como progreso en AP."),
        {},
    ),
    "oatchi_logic": (
        ("Oatchi Progression", "Locks Oatchi's size, Rush, and Ride in-game until you receive 3 Progressive Oatchi copies (Adult -> Rush -> Ride)."),
        ("Progresión de Oatchi", "Bloquea el tamaño, la embestida y la montura de Oatchi en vivo hasta recibir 3 copias de Progressive Oatchi (Adulto -> Rush -> Ride)."),
        {},
    ),
    "surface_treasures": (
        ("Extra Surface Treasures", "Add 14 supplemental Sun-Speckled Terrace treasures."),
        ("Tesoros de superficie extra", "Añade 14 marcadores extra de Patio soleado."),
        {},
    ),
    "creaturesanity": (
        ("Creaturesanity", "Turn every hostile creature encounter in active areas into an AP check."),
        ("Creaturesanity", "Convierte cada encuentro hostil de las áreas activas en un check AP."),
        {},
    ),
    "encounter_checks": (
        ("Encounter Slots", "Add one check per raw creature encounter slot (legacy)."),
        ("Encuentros de criaturas", "Añade un check por cada ranura de encuentro (clásico)."),
        {},
    ),
    "exploration_checks": (
        ("Exploration Checks", "Add daytime discovery checks for entrances, routes, and materials."),
        ("Exploración", "Añade descubrimientos de entradas, rutas y materiales."),
        {},
    ),
    "wild_pikmin_checks": (
        ("Wild Pikmin Checks", "Add wild Pikmin discovery checks in caves and Olimar maps."),
        ("Pikmin salvajes", "Añade hallazgos de Pikmin salvajes en cuevas y Olimar."),
        {},
    ),
    "breakable_checks": (
        ("Breakables & Piles", "Add checks for breakable objects and collectible pellet piles."),
        ("Rompibles y pilas", "Añade checks para objetos rompibles y pilas de pellets."),
        {},
    ),
    "mechanism_checks": (
        ("Mechanisms & Routes", "Add checks for gates, switches, and interactive mechanisms."),
        ("Mecanismos y rutas", "Añade checks para puertas, interruptores y mecanismos."),
        {},
    ),
    "discovery_checks": (
        ("World Discoveries", "Add discovery checks for environmental features and bases."),
        ("Entorno y bases", "Añade descubrimientos de elementos del entorno y bases."),
        {},
    ),
    "sparklium_checks": (
        ("Sparklium Milestone Checks", "Add live checks when reaching Sparklium milestones (capped to active areas)."),
        ("Checks de Sparklium", "Añade checks en vivo al alcanzar hitos de Sparklium (limitado a las áreas activas)."),
        {
            "off": (
                "Off",
                "Desactivado",
                "No Sparklium milestone checks.",
                "Sin checks por hitos de Sparklium.",
            ),
            "every_100": (
                "Every 100",
                "Cada 100",
                "One check every 100 Sparklium (100..13,000; up to 130 checks).",
                "Un check cada 100 de Sparklium (100..13,000; hasta 130 checks).",
            ),
            "every_500": (
                "Every 500",
                "Cada 500",
                "One check every 500 Sparklium (500..13,000; up to 26 checks).",
                "Un check cada 500 de Sparklium (500..13,000; hasta 26 checks).",
            ),
            "every_1000": (
                "Every 1000",
                "Cada 1000",
                "One check every 1000 Sparklium (1000..13,000; up to 13 checks).",
                "Un check cada 1000 de Sparklium (1000..13,000; hasta 13 checks).",
            ),
            "area_thresholds": (
                "Area Thresholds",
                "Umbrales de área",
                "Checks at the 5 vanilla area thresholds (1500, 4000, 7000, 11000, 13000).",
                "Checks en los 5 umbrales de área vanilla (1500, 4000, 7000, 11000, 13000).",
            ),
        },
    ),
    "pass_placement": (
        ("Area Pass Placement", "Where Area Passes may be placed across the multiworld."),
        ("Ubicación de pases", "Dónde pueden aparecer los pases de área."),
        {
            "anywhere": ("Anywhere", "Cualquiera", "Any player's world.", "Tu mundo o el de otro jugador."),
            "local": ("Local", "Local", "Only inside your Pikmin 4 world.", "Solo en tu mundo de Pikmin 4."),
            "other": ("Other world", "Otro mundo", "Only in another player's world (multiworld).", "Solo en el mundo de otro jugador."),
        },
    ),
    "key_placement": (
        ("Cave Key Placement", "Where Cave Keys / Cave Access may be placed."),
        ("Ubicación de llaves", "Dónde pueden aparecer las llaves de cuevas."),
        {
            "anywhere": ("Anywhere", "Cualquiera", "Any player's world.", "Tu mundo o el de otro jugador."),
            "local": ("Local", "Local", "Only inside your Pikmin 4 world.", "Solo en tu mundo de Pikmin 4."),
            "other": ("Other world", "Otro mundo", "Only in another player's world (multiworld).", "Solo en el mundo de otro jugador."),
        },
    ),
    "story_placement": (
        ("Story Item Placement", "Where Onions, Flarlic, rescues, and Oatchi may be placed."),
        ("Objetos de historia", "Dónde aparecen cebollas, Flarlic, rescates y Oatchi."),
        {
            "anywhere": ("Anywhere", "Cualquiera", "Any player's world.", "Tu mundo o el de otro jugador."),
            "local": ("Local", "Local", "Only inside your Pikmin 4 world.", "Solo en tu mundo de Pikmin 4."),
            "other": ("Other world", "Otro mundo", "Only in another player's world (multiworld).", "Solo en el mundo de otro jugador."),
        },
    ),
    "token_placement": (
        ("Treasure Token Placement", "Where Treasure Tokens may be placed (Treasure Hunt only)."),
        ("Ubicación de tokens", "Dónde aparecen los Treasure Token."),
        {
            "anywhere": ("Anywhere", "Cualquiera", "Any player's world.", "Tu mundo o el de otro jugador."),
            "local": ("Local", "Local", "Only inside your Pikmin 4 world.", "Solo en tu mundo de Pikmin 4."),
            "other": ("Other world", "Otro mundo", "Only in another player's world (multiworld).", "Solo en el mundo de otro jugador."),
        },
    ),
    "randomizer": (
        ("Legacy Randomizer Mode", "Fallback placement rule for older YAML configs."),
        ("Modo clásico", "Regla de respaldo para YAML antiguos."),
        {
            "multiworld": ("Multiworld", "Multiworld", "Progression items can go to other worlds.", "Los objetos de progreso pueden viajar a otros mundos."),
            "local_progression": ("Local", "Local", "Keep progression inside Pikmin 4.", "Mantiene el progreso dentro de Pikmin 4."),
        },
    ),
}

# Spanish labels/descriptions for Dandori keys (English is canonical in dandori_preset.py).
DANDORI_ES = {
    "randCreatures": ("Aleatorizar enemigos", "Sustituye criaturas por otras."),
    "randEnemyDrops": ("Aleatorizar caídas de enemigos", "Cambia los objetos que dejan los enemigos."),
    "allCreaturesDrop": ("Todos dejan algo", "Añade caídas a criaturas que no las tenían."),
    "creatureDropChance": ("Probabilidad de caída (%)", "Probabilidad al añadir caídas."),
    "randGenerateNums": ("Aleatorizar cantidades", "Cambia la cantidad generada por actor."),
    "randGenerateNumLimit": ("Límite de cantidad", "Máximo de entidades generadas por actor."),
    "randBossGenerateNums": ("Aleatorizar cantidad de jefes", "Permite variar las cantidades de jefes."),
    "randBossGenerateNumLimit": ("Límite de jefes", "Máximo de jefes por actor."),
    "retainSpawners": ("Conservar generadores", "Conserva los generadores y cambia su contenido."),
    "retainNonBosses": ("Separar enemigos comunes", "Los comunes se sustituyen por comunes."),
    "retainBosses": ("Separar jefes", "Los jefes se sustituyen por jefes."),
    "allBosses": ("Solo jefes", "Usa jefes como candidatos de criaturas."),
    "retainWildPikmin": ("Conservar Pikmin salvajes", "Mantiene sus tipos originales."),
    "bossesCanDrop": ("Permitir jefes en caídas", "Incluye jefes en el conjunto de caídas."),
    "bossDropChance": ("Probabilidad de jefes (%)", "Probabilidad de incluir jefes en ese conjunto."),
    "noOverworldSnowfake": ("Excluir Snowfake de superficie", "Evita su aparición al aire libre."),
    "asInfiniteChance": ("Generadores infinitos (%)", "Probabilidad de generación infinita."),
    "asLimit": ("Límite de generador", "Cantidad máxima del generador."),
    "asIntervalLimit": ("Intervalo máximo", "Segundos máximos entre generaciones."),
    "randTreasures": ("Aleatorizar tesoros", "Sustituye tesoros por otros."),
    "retainOSTOnions": ("Conservar cebollas de Olimar", "Mantiene las cebollas amarilla y azul de Olimar."),
    "randMaterialPiles": ("Material extra", "Variación máxima por pila (-999 a 999; admite negativos)."),
    "randPortals": ("Aleatorizar portales", "Cambia los destinos de las entradas."),
    "randOverworldOnly": ("Solo portales exteriores", "Limita los cambios de portal a la superficie."),
    "randDisabled": ("Aleatorizar Pikmin excluidos", "Cambia los tipos permitidos en las cuevas."),
    "retainExits": ("Conservar salidas", "La salida vuelve a la entrada correspondiente."),
    "randObjects": ("Aleatorizar objetos secundarios", "Cambia objetos no esenciales."),
    "forceCaves": ("Forzar cambios en cuevas", "Incluye objetos de cuevas. Puede afectar rutas."),
    "objectsLfL": ("Objetos por objetos", "Conserva la categoría de objeto al sustituir."),
    "hazardsLfL": ("Riesgos por riesgos", "Restringe los cambios entre riesgos del suelo."),
    "excludeGates": ("Excluir puertas", "Conserva las puertas intactas."),
    "gatesDrop": ("Puertas con caídas", "Permite caídas de puertas. Puede causar fallos."),
    "randObjectDrops": ("Aleatorizar caídas de objetos", "Cambia caídas existentes."),
    "allObjectsDrop": ("Todos los objetos dejan algo", "Añade caídas a objetos sin ellas."),
    "objectDropChance": ("Probabilidad de caída (%)", "Probabilidad al añadir caídas de objetos."),
    "objectsKeepGenerateNum": ("Conservar cantidades de objetos", "Mantiene la cantidad al convertir en criatura."),
    "randStartingOnion": ("Aleatorizar cebolla inicial", "Cambia el tipo inicial de Pikmin."),
    "randAllOnions": ("Aleatorizar otras cebollas", "Cambia otros tipos de cebolla en su posición."),
    "startingFlarlics": ("Flarlic iniciales", "Cantidad de Flarlic iniciales en el puesto."),
    "randMaxDrops": ("Máximo por caída", "Máximo de unidades de cada tipo por caída."),
    "dropLimitMax": ("Tipos máximos por caída", "Máximo de tipos diferentes por caída."),
    "randomiseNight": ("Aleatorizar noche", "Usa el conjunto nocturno en expediciones."),
    "rebirthInterval": ("Intervalo de reaparición", "Días hasta que reaparecen grupos."),
    "randIntFunction": ("Función aleatoria", "Even distribuye igual. LowWeighted favorece valores bajos."),
    "creatureWeights": ("Pesos de criaturas", "Frecuencia relativa por criatura. 0 la excluye."),
}

STAT_LABELS_ES = {
    "creatureWeightMultiplier": ("Peso de criaturas", "escala el peso para cargar enemigos"),
    "healthMultiplier": ("Salud de criaturas", "escala la vida de los enemigos"),
    "creatureSparkliumMultiplier": ("Sparklium de criaturas", "escala el Lustronio que sueltan los enemigos"),
    "treasureWeightMultiplier": ("Peso de tesoros", "escala el peso para cargar tesoros"),
    "sproutMultiplier": ("Brotes", "escala los brotes de Pikmin generados"),
    "shopMultiplier": ("Precios de tienda", "escala los precios de materiales en la tienda de Russ"),
    "shopUnlockMultiplier": ("Requisitos de tienda", "escala el Lustronio/progreso para desbloquear objetos de Russ"),
    "freezeMultiplier": ("Acumulación de hielo", "escala el hielo necesario para congelar enemigos"),
    "freezeDamageMultiplier": ("Daño al congelar", "escala el daño extra recibido al estar congelado"),
    "purpleDirectHitMultiplier": ("Impacto púrpura", "escala el daño del impacto directo de Pikmin morados"),
    "poisonDamageMultiplier": ("Daño de veneno", "escala el daño por veneno de Pikmin blancos"),
}

for _base_key, (_es_label, _es_desc) in STAT_LABELS_ES.items():
    DANDORI_ES[_base_key + "Min"] = (f"{_es_label} · mín.", f"Límite mínimo ({_es_desc}; 100 = normal).")
    DANDORI_ES[_base_key + "Max"] = (f"{_es_label} · máx.", f"Límite máximo ({_es_desc}; 100 = normal).")


DANDORI_DISABLED_ES = {
    "randPortals": "Activa Aleatorizar portales para usar este ajuste.",
    "randObjects": "Activa Aleatorizar objetos secundarios para usar este ajuste.",
    "allObjectsDrop": "Activa Todos los objetos dejan algo para usar este ajuste.",
    "randAllOnions": "Activa Aleatorizar otras cebollas para usar este ajuste.",
    "randCreaturesOrObjects": "Activa aleatorizar criaturas u objetos para usar este ajuste.",
    "allCreaturesDrop": "Activa Todos dejan algo para usar este ajuste.",
    "randGenerateNums": "Activa Aleatorizar cantidades para usar este límite.",
    "randBossGenerateNums": "Activa Aleatorizar cantidad de jefes para usar este límite.",
    "bossesCanDrop": "Activa Permitir jefes en caídas para usar esta probabilidad.",
    "allBosses": "Se ignora cuando Solo jefes está activado.",
}

DISABLED_REASON_KEYS = {
    "randOverworldOnly": "randPortals",
    "randDisabled": "randPortals",
    "retainExits": "randPortals",
    "forceCaves": "randObjects",
    "objectsLfL": "randObjects",
    "hazardsLfL": "randObjects",
    "excludeGates": "randObjects",
    "gatesDrop": "randObjects",
    "randObjectDrops": "randObjects",
    "allObjectsDrop": "randObjects",
    "objectsKeepGenerateNum": "randObjects",
    "randMaterialPiles": "randObjects",
    "objectDropChance": "allObjectsDrop",
    "retainOSTOnions": "randAllOnions",
    "randEnemyDrops": "randCreaturesOrObjects",
    "allCreaturesDrop": "randCreaturesOrObjects",
    "randGenerateNums": "randCreaturesOrObjects",
    "randBossGenerateNums": "randCreaturesOrObjects",
    "retainSpawners": "randCreaturesOrObjects",
    "retainNonBosses": "allBosses",
    "retainBosses": "allBosses",
    "allBosses": "randCreaturesOrObjects",
    "retainWildPikmin": "randCreaturesOrObjects",
    "bossesCanDrop": "randCreaturesOrObjects",
    "noOverworldSnowfake": "randCreaturesOrObjects",
    "asInfiniteChance": "randCreaturesOrObjects",
    "asLimit": "randCreaturesOrObjects",
    "asIntervalLimit": "randCreaturesOrObjects",
    "creatureDropChance": "allCreaturesDrop",
    "randGenerateNumLimit": "randGenerateNums",
    "randBossGenerateNumLimit": "randBossGenerateNums",
    "bossDropChance": "bossesCanDrop",
}


def ot(key: str, lang: str = "en", **kwargs) -> str:
    table = UI_TEXT.get(lang, UI_TEXT["en"])
    text = table.get(key, UI_TEXT["en"].get(key, key))
    return text.format(**kwargs) if kwargs else text


QOL_OPTIONS_META = {
    "qol_fast_seeds": (
        ("Seed Drop Speed", "Speeds up how fast Pikmin seeds fall from the Onion (GravityScale). Does not affect carrying speed."),
        ("Caída de semillas", "Acelera qué tan rápido caen las semillas Pikmin desde la cebolla (GravityScale). No afecta la velocidad al cargar."),
        {
            "vanilla": ("1× Vanilla", "1× Vanilla", "Standard Pikmin 4 fall speed (0.25).", "Velocidad original de Pikmin 4 (0.25)."),
            "4x": ("4× Fast", "4× Rápido", "Faster sprout fall speed (1.0).", "Caída acelerada de semillas (1.0)."),
            "10x": ("10× Instant", "10× Rápida+", "Sandbox-verified rapid fall speed (2.5).", "Caída ultrarrápida verificada en sandbox (2.5)."),
        },
    ),
    "qol_skip_tutorials": (
        ("Skip Tutorial Prompts", "Disables repetitive in-field tutorial and area-guide triggers (DT_QuestTutorial, DT_QuestEtc). Essential prompts stay."),
        ("Omitir tutoriales", "Desactiva avisos repetitivos de tutorial y guías de zona (DT_QuestTutorial, DT_QuestEtc). Mantiene los esenciales."),
        {},
    ),
    "qol_skip_cutscenes": (
        ("Skip Discovery Cutscenes", "Skips Onion, treasure, and Oatchi discovery cutscenes plus non-essential demos (DT_QuestDemoTrigger, DPP_*)."),
        ("Omitir cinemáticas", "Omite cinemáticas de descubrimiento de cebollas, tesoros y Oatchi y demos no esenciales (DT_QuestDemoTrigger, DPP_*)."),
        {},
    ),
    "qol_skip_chatter": (
        ("Skip Hint Bubbles", "Silences repetitive announcement triggers and popup bubbles (DT_QuestAnnounceTrigger, DT_AnnouncePriority). Night/Dandori warnings stay."),
        ("Omitir avisos/globos", "Silencia avisos y globos emergentes repetitivos (DT_QuestAnnounceTrigger, DT_AnnouncePriority). Alertas de Noche/Dandori siguen."),
        {},
    ),
    "qol_skip_first_day": (
        ("Auto-Skip First Day", "Automatically accepts the game's prompt to skip Olimar's intro/tutorial first day on new saves (recommended for AP)."),
        ("Omitir primer día", "Acepta automáticamente la opción del juego para saltar el primer día/tutorial de Olimar en partidas nuevas (recomendado para AP)."),
        {},
    ),
    "qol_no_creature_sparklium": (
        ("No Creature Sparklium", "Creatures give 0 Sparklium when carried to the ship (checks only). Keeps Olimar's Poko intact."),
        ("Sin Lustronio de enemigos", "Los monstruos dan 0 Lustronio al llevarlos a la nave (solo checks). Mantiene intactos los Pokos de Olimar."),
        {},
    ),
    "qol_oatchi_carry_speed": (
        ("Oatchi Carry Speed", "Speeds up Oatchi while carrying treasures (DT_MoveSpeedRate.HappyOtakara)."),
        ("Velocidad de Oatchi al cargar", "Acelera a Oatchi (el perrito amarillo) cuando lleva tesoros (DT_MoveSpeedRate.HappyOtakara)."),
        {
            "vanilla": ("1× Vanilla", "1× Vanilla", "Standard carrying speed multiplier (0.5).", "Velocidad original al cargar tesoros (0.5)."),
            "2x": ("2× Fast", "2× Rápido", "Full running speed while carrying (1.0).", "Corre a velocidad normal llevando tesoros (1.0)."),
            "4x": ("4× Turbo", "4× Turbo", "Double speed while carrying treasures (2.0).", "Doble velocidad llevando tesoros (2.0)."),
        },
    ),
}


def qol_meta(key: str, lang: str = "en") -> tuple[str, str, dict]:
    en_pair, es_pair, raw_choices = QOL_OPTIONS_META[key]
    label, desc = es_pair if lang == "es" else en_pair
    choices = {}
    for ck, (cen, ces, den, des) in raw_choices.items():
        choices[ck] = (ces, des) if lang == "es" else (cen, den)
    return label, desc, choices


def ap_meta(key: str, lang: str = "en") -> tuple[str, str, dict]:
    en_pair, es_pair, raw_choices = AP_OPTIONS_META[key]
    label, desc = es_pair if lang == "es" else en_pair
    choices = {}
    for ck, (cen, ces, den, des) in raw_choices.items():
        choices[ck] = (ces, des) if lang == "es" else (cen, den)
    return label, desc, choices


def dandori_meta(key: str, en_label: str, en_desc: str, lang: str = "en") -> tuple[str, str]:
    if lang == "es" and key in DANDORI_ES:
        return DANDORI_ES[key]
    return en_label, en_desc


def disabled_reason(key: str, en_reason: str, values: dict, lang: str = "en") -> str:
    if lang != "es":
        return en_reason
    if key in ("retainNonBosses", "retainBosses") and values.get("allBosses"):
        return DANDORI_DISABLED_ES["allBosses"]
    if key in ("retainNonBosses", "retainBosses"):
        return DANDORI_DISABLED_ES["randCreaturesOrObjects"]
    reason_key = DISABLED_REASON_KEYS.get(key)
    return DANDORI_DISABLED_ES.get(reason_key, en_reason)
