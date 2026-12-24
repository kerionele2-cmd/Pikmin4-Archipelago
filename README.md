<div align="center">

<img src="assets/title/archipelago-floral-preview.png" alt="Pikmin 4 Archipelago" width="380" />

# Pikmin 4 · Archipelago (Pluckomp)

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
- **Hook nativo `GiveTreasure` (`main + 0x1f03570`)**: detecta al instante los tesoros recogidos (y prepara la base para *treasure shuffle* completo).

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
| `worlds/pikmin4/` | Mundo de Archipelago (`Pikmin4World`), catálogo de 215 tesoros reales y pruebas. |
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
- [x] Catálogo de 215 tesoros reales e ítems `Treasure: ...` en `.apworld`
- [x] Hook `GiveTreasure` (`main + 0x1f03570`) y cola inversa de entrega en `pluckomp-ap.exe`
- [x] Nuevo objetivo `rescue_olimar` (`Olimar Rescued`) y título `Misión : Ganar Archipelago`
- [x] Base de **Creaturesanity** (`creaturesanity`, 114 especies reales + hook `GiveCreature` en `main + 0x1f04600`)
- [ ] Enlazar derrotas de `p4ap-creatures.log` al envío automático de checks
- [ ] Flarlic progresivo en vivo dentro del juego (`20 → 30 → … → 100` Pikmin)
- [ ] Detección de múltiples rescates por mapa (`GiveRescue`)
