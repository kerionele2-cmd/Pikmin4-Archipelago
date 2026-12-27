<div align="center">

<img src="assets/title/archipelago-floral-preview.png" alt="Pikmin 4 Archipelago" width="380" />

# Pikmin 4 · Archipelago (Pluckomp)

**🇺🇸 [English](README.md) · 🇪🇸 Español**

**Integración experimental de [Archipelago](https://archipelago.gg/) para [Pluckomp 0.4.0](https://github.com/TheDemandingNinja/Pluckomp/releases/tag/v0.4.0) (*Pikmin 4* v2.0.0)**

![Estado](https://img.shields.io/badge/estado-beta%20experimental-a7e05a?style=flat-square)
![Archipelago](https://img.shields.io/badge/Archipelago-0.6.8-5ec4b6?style=flat-square)
![Pluckomp](https://img.shields.io/badge/Pluckomp-0.4.0-4f8ef7?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.12%2B-ffd43b?style=flat-square)

</div>

> **Aviso importante:** Este repositorio **no contiene archivos del juego** (`romfs/`, `exefs/`, claves, binarios de Pluckomp ni `config.local.json`). Necesitas tu propia copia legal de *Pikmin 4* v2.0.0 y una instalación de **Pluckomp 0.4.0**.

---

## Características principales

- **Lanzador de escritorio moderno** (`Pikmin 4 Launcher.exe`): tema oscuro botánico con 6 secciones claras (**Jugar**, **Opciones**, **Tracker**, **Partidas**, **Ajustes** y **Registro**).
- **Contenedor `.appikmin4` estilo OOTRR**: compatible con el enlace de descarga de `archipelago.gg`. Al abrirlo, el lanzador carga automáticamente **servidor**, **slot** y **seed** y construye el parche local sin tocar el `romfs` original.
- **Objetivo AP integrado en el juego (`mission.pak`)**: reemplaza el texto de la primera misión de forma estática mediante archivos `.locres`, sin escaneo en vivo ni caídas de FPS.
- **Iconos de mando en el juego**: selector integrado en **Ajustes → Botones del mando** para **Nintendo (Original)**, **PS5 (DualSense)**, **PS4 (DualShock 4)** y **Xbox**.
- **215 tesoros reales** (`OTA...`) con nombres oficiales en inglés y español (`worlds/pikmin4/real_treasures.json`), respetando las áreas elegidas en el YAML (`first_two`, `first_three`, `all_areas`), cuevas (`CAVE_PARENT`) y puesto de rescate.
- **Skip de tutoriales/diálogos repetitivos**: omite avisos de relleno manteniendo los controles en pantalla y los desbloqueos de historia intactos.
- **6 objetivos disponibles** (`goal`) con porcentajes configurables (`treasure_goal_percentage` y **`area_goal_percentage`**, `10–100%`):
  - *Ítems / tokens AP:* `treasure_hunt`, `unlock_areas` (compatible con pases individuales y progresivos), `expand_field` (8 *Flarlic*).
  - *Eventos de historia en el juego:* `rescue_olimar` (`bPostEndingSave` en `save+0x1268`), `olimar_shipwreck` (`bPostEndingSaveHeroStory` en `save+0x1269`) y `defeat_louie` (`BOSSINU2` en `CAVE016_F19`).
- **8 cebollas individuales (`randomize_red_onion`) + Glow Pikmin**: cada tipo se desbloquea en vivo (`UniteOnyon` / `UnionPikmin` / `OnyonPikminNum` en `save+0x290`) con exactamente **5 Pikmin** al desbloquearse (incluyendo **Rojo** opcionalmente, con `retainWildPikmin: false` en Dandori), y `Glow Pikmin` se requiere junto a los rescates para las expediciones nocturnas (`include_night`).
- **Flarlic progresivo en vivo**: amplía el límite del escuadrón (`20 → 30 → … → 100`) directamente en `save+0x368` al recibir el ítem.
- **Lustronio instantáneo en el HUD + Pases de área (`Requiere Pase AP`)**: entrega segura mediante `AddSparklium(spark_mgr, delta, 1)` (`main+0x1ca96e0`) y `AddOtakaraSparklium` (`main+0x1cabf10`), actualizando el contador de la esquina en vivo en cualquier área o cueva.
- **Banners de notificación estilo Pikmin 4 (`P4NT1`) + 10 sonidos aleatorios**: cola flotante translúcida en el lado derecho coloreada por tipo de ítem, con 10 chimes orgánicos sintetizados en memoria (marimba, pop de hoja, arpa, kalimba, gota de rocío, silbato, madera, campanilla, lluvia y celesta) y cooldown de `1.2 s`.
- **Tracker con mapa interactivo, badges de ítems clave y lógica de accesibilidad estilo OoT / PopTracker**: vista **`Lista`** y **`Mapa`** con zoom, paneo, etiquetas en español (*Patio soleado*, *Cueva 3 · Piso 2*, etc.), doble clic para centrar en el mapa, barra visual de las **8 cebollas + Glow + Oatchi + 4 rescates + Flarlic/Cap**, los 5,801 marcadores reales y colores **`Accesible` (verde)**, **`Bloqueada` (rojo, mostrando qué falta)** y **`Hecha` (gris)**.
- **Option Creator ordenado (`grassFlowers`)**: 6 grupos claros (`Goal & Difficulty`, `Areas & Access`, `Pikmin & Story`, `Extra Checks`, `Item Placement` y `Map Randomizer (Dandori)` contraído por defecto).
- **Creaturesanity con lógica de combate y rescates en vivo**: hooks en `GiveCreature` (`main+0x1f04600`) y `GiveRescue` (`main+0x1f03bb0`) para enviar checks al instante sin esperar al final del día.
- **Compatibilidad Windows y Linux**: CI en GitHub Actions ejecuta la suite completa (`39/39`) en `windows-latest` y `ubuntu-latest`; las llamadas de audio WinMM en `native/p4ap_boot.c` están protegidas con `#ifdef _WIN32`.
- **YAMLs de ejemplo**: `examples/Pikmin4.yaml` y `examples/keiron-test.yaml`.

---

## Inicio rápido (Beta testers)

1. Descarga de **Releases**:
   - `Pikmin 4 Launcher.exe`
   - `pikmin4.apworld`
2. Copia `pikmin4.apworld` a la carpeta `custom_worlds/` de tu instalación de **Archipelago 0.6.8** (o súbelo al generar la sala en `archipelago.gg`).
3. Abre **`Pikmin 4 Launcher.exe`**:
   - Ve a **Ajustes** y verifica que todas las rutas (`Archipelago`, `Python`, `Pluckomp`, `exefs`, `romfs`) aparezcan en verde (`✓`).
   - *(Opcional)* Elige tus **Botones del mando en el juego** (**Nintendo / PS5 / PS4 / Xbox**) y pulsa **Guardar ajustes**.
4. Ve a **Jugar** → **Abrir .appikmin4** y selecciona el archivo descargado de tu sala en `archipelago.gg`.
5. Pulsa **▶ Iniciar sesión**.

---

## Estructura del repositorio

| Carpeta | Contenido |
| --- | --- |
| `worlds/pikmin4/` | Mundo de Archipelago (`Pikmin4World`), catálogos de tesoros y náufragos, y pruebas. |
| `client/` | Cliente de `CommonClient`, puente de archivos (`bridge.py`) y simulador. |
| `native/` | Adaptador C y hooks para el runtime de Pluckomp 0.4.0 (`p4ap_boot.c`, `p4ap_maps.h`). |
| `tools/` | Lanzador GUI, generador de `.pak` / mapas IoStore, botones de mando y empaquetador. |
| `assets/` | Icono del lanzador y arte propio del logo floral de Archipelago. |
| `tests/` | Suite de pruebas unitarias (`unittest`). |
| `docs/` | Notas técnicas del puente, lógica, Dandori y hoja de ruta. |

---

## Desarrollo y pruebas

```powershell
# Compilar dist/pikmin4.apworld
py -3 tools/build_world.py

# Ejecutar pruebas unitarias
py -3 -m unittest discover -s tests -v

# Compilar Pikmin 4 Launcher.exe (requiere PyInstaller en el venv del launcher)
.\build\launcher-venv\Scripts\python.exe tools/build_launcher.py
```

---

## Estado y hoja de ruta

- [x] Lanzador rediseñado con auto-carga de sala desde `.appikmin4`
- [x] Parche estático `mission.pak` (objetivo dinámico sin lag)
- [x] Iconos de mando PS5 / PS4 / Xbox / Nintendo en el juego
- [x] Skip de tutoriales y diálogos repetitivos
- [x] Catálogo de 215 tesoros reales (`real_treasures.json`) y 29 náufragos (`real_castaways.json`)
- [x] Hook `GiveTreasure` (`main + 0x1f03570`) y entrega instantánea de Lustronio en el HUD (`AddSparklium(..., 1)` + `AddOtakaraSparklium`)
- [x] 6 objetivos (`treasure_hunt`, `unlock_areas` con `area_goal_percentage`, `expand_field` + eventos `rescue_olimar`, `olimar_shipwreck`, `defeat_louie`)
- [x] 8 cebollas individuales en vivo (`5` Pikmin c/u, `randomize_red_onion` opcional, `save+0x290`) + `Glow Pikmin` para expediciones nocturnas
- [x] **Flarlic progresivo en vivo** (`20 → 30 → … → 100` Pikmin, `save+0x368`)
- [x] Bloqueo de zonas por Pase AP con texto `Requiere Pase AP` en `mission.pak`
- [x] Banners de notificación nativos estilo Pikmin 4 (`P4NT1`) + **10 sonidos aleatorios** con cooldown de `1.2 s`
- [x] **Tracker con Mapa interactivo** + accesibilidad lógica (`Accesible` / `Bloqueada` / `Hecha`)
- [x] **Option Creator ordenado** en 6 `OptionGroup`s (`grassFlowers`)
- [x] **Creaturesanity** en vivo (`GiveCreature`, `main + 0x1f04600`) con lógica de combate y **rescates en vivo** (`GiveRescue`, `main + 0x1f03bb0`)
- [x] Auto-follow de mapa en el Tracker (`current-level.native` + checkbox `Seguir zona` + contadores en vivo)
- [x] Release `v0.1.0-beta.6`
