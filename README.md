<div align="center">

<img src="assets/title/archipelago-floral-preview.png" alt="Pikmin 4 Archipelago" width="380" />

# Pikmin 4 · Archipelago (Pluckomp)

**🇺🇸 English · 🇪🇸 [Español](README.es.md)**

**Experimental [Archipelago](https://archipelago.gg/) integration for [Pluckomp 0.4.0](https://github.com/TheDemandingNinja/Pluckomp/releases/tag/v0.4.0) (*Pikmin 4* v2.0.0)**

![Status](https://img.shields.io/badge/status-experimental%20beta-a7e05a?style=flat-square)
![Archipelago](https://img.shields.io/badge/Archipelago-0.6.8-5ec4b6?style=flat-square)
![Pluckomp](https://img.shields.io/badge/Pluckomp-0.4.0-4f8ef7?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.12%2B-ffd43b?style=flat-square)

</div>

> **Important notice:** This repository **does not contain any game files** (`romfs/`, `exefs/`, keys, Pluckomp binaries, or `config.local.json`). You need your own legal copy of *Pikmin 4* v2.0.0 and an installation of **Pluckomp 0.4.0**.

---

## Key Features

- **Modern desktop launcher** (`Pikmin 4 Launcher.exe`): botanical dark theme with 6 clear sections (**Play**, **Options**, **Tracker**, **Games**, **Settings**, and **Log**).
- **`.appikmin4` patch container (OOTRR-style)**: compatible with `archipelago.gg` downloads. Opening one automatically loads **server**, **slot**, and **seed** and builds your local patch without modifying the original `romfs`.
- **In-game AP mission objective (`mission.pak`)**: statically replaces the first mission card via `.locres` files with zero live scanning or FPS impact.
- **In-game controller icons**: built-in selector in **Settings → Controller buttons** for **Nintendo (Original)**, **PS5 (DualSense)**, **PS4 (DualShock 4)**, and **Xbox**.
- **215 real treasures** (`OTA...`) with official English & Spanish names (`worlds/pikmin4/real_treasures.json`) and **29 castaways** (`real_castaways.json`), respecting YAML area scope (`first_two`, `first_three`, `all_areas`), caves (`CAVE_PARENT`), and Rescue Command Post.
- **Skip repetitive tutorials/dialogues**: trims filler prompts while keeping on-screen controls and story unlocks intact.
- **6 goals** (`goal`) with configurable percentages (`treasure_goal_percentage` and **`area_goal_percentage`**, `10–100%`):
  - *Item / token goals:* `treasure_hunt`, `unlock_areas` (individual or progressive passes), `expand_field` (8 *Flarlic*).
  - *In-game story event goals:* `rescue_olimar` (`bPostEndingSave` at `save+0x1268`), `olimar_shipwreck` (`bPostEndingSaveHeroStory` at `save+0x1269`), and `defeat_louie` (`BOSSINU2` on `CAVE016_F19`).
- **8 individual Onions (`randomize_red_onion`) + Glow Pikmin**: every color unlocks live (`UniteOnyon` / `UnionPikmin` / `OnyonPikminNum` at `save+0x290`) with **5 Pikmin** each (optionally including **Red Onion**, disabling wild Pikmin via `retainWildPikmin: false` in Dandori), and `Glow Pikmin` is required alongside rescues for Night Expeditions (`include_night`).
- **Live progressive Flarlic**: increases field squad limit (`20 → 30 → … → 100`) directly at `save+0x368` upon receiving each item.
- **Instant HUD Sparklium + AP Area Pass locking**: safe delivery via `AddSparklium(spark_mgr, delta, 1)` (`main+0x1ca96e0`) and `AddOtakaraSparklium` (`main+0x1cabf10`) updates the top-right counter live in any area or cave, while locked areas display `Requires AP Area Pass` / `Requiere Pase AP`.
- **Native Pikmin 4-style toast banners (`P4NT1`) + 10 randomized chimes**: translucent blue right-side stack color-coded by AP item flag, paired with 10 procedural organic sounds (marimba, leaf pop, harp, kalimba, dewdrop, whistle, woodblock, bellflower, raindrop, celesta) and a `1.2 s` burst cooldown.
- **Interactive Tracker Map, key-item badges & OoT/PopTracker-style logic**: **`List`** and **`Map`** views with zoom/pan, friendly area/cave labels, double-click jump-to-map, a live strip of all **8 Onions + Glow + Oatchi + 4 rescues + Flarlic/Cap**, all 5,801 real coordinates, **`Accessible` (green)** / **`Blocked` (red, showing missing items)** / **`Done` (gray)** colors, and **`Follow zone`** auto-tracking via `current-level.native`.
- **Organized Options Creator (`grassFlowers`)**: 6 labeled groups (`Goal & Difficulty`, `Areas & Access`, `Pikmin & Story`, `Extra Checks`, `Item Placement`, and collapsed `Map Randomizer (Dandori)`).
- **Live Creaturesanity & Rescue hooks**: `GiveCreature` (`main+0x1f04600`) with conservative combat logic and `GiveRescue` (`main+0x1f03bb0`) report checks immediately without waiting for end of day.
- **Windows & Linux support**: GitHub Actions CI runs the full unit test suite (`39/39`) on both `windows-latest` and `ubuntu-latest`; WinMM audio in `native/p4ap_boot.c` is guarded with `#ifdef _WIN32`, and `Start Pikmin AP.sh` auto-fixes `chmod +x` on `pluckomp_xlate`.
- **Example YAMLs**: `examples/Pikmin4.yaml` and `examples/keiron-test.yaml`.

---

## Quick Start (Beta testers)

1. Download from **Releases**:
   - `Pikmin 4 Launcher.exe`
   - `pikmin4.apworld`
2. Copy `pikmin4.apworld` into `custom_worlds/` inside your **Archipelago 0.6.8** installation (or upload it when generating on `archipelago.gg`).
3. Open **`Pikmin 4 Launcher.exe`**:
   - Go to **Settings** and confirm all paths (`Archipelago`, `Python`, `Pluckomp`, `exefs`, `romfs`) show green (`✓`).
   - *(Optional)* Choose your **in-game controller icons** (**Nintendo / PS5 / PS4 / Xbox**) and click **Save settings**.
4. Go to **Play** → **Open .appikmin4** and select the file downloaded from your `archipelago.gg` room.
5. Click **▶ Start session**.

---

## Repository Structure

| Folder | Contents |
| --- | --- |
| `worlds/pikmin4/` | Archipelago world (`Pikmin4World`), real treasure/castaway catalogs, and rules. |
| `client/` | `CommonClient` adapter, atomic file bridge (`bridge.py`), and simulator. |
| `native/` | C adapter and hooks for the Pluckomp 0.4.0 runtime (`p4ap_boot.c`, `p4ap_maps.h`). |
| `tools/` | Desktop launcher GUI, `.pak` / IoStore map patchers, controller icons, and packager. |
| `assets/` | Launcher icon and custom floral Archipelago title art. |
| `tests/` | Unit test suite (`unittest`). |
| `docs/` | Technical notes on bridge, logic, Dandori, and roadmap. |

---

## Development & Testing

```powershell
# Build dist/pikmin4.apworld
py -3 tools/build_world.py

# Run unit tests
py -3 -m unittest discover -s tests -v

# Build Pikmin 4 Launcher.exe (requires PyInstaller in launcher venv)
.\build\launcher-venv\Scripts\python.exe tools/build_launcher.py
```

---

## Status & Roadmap

- [x] Modern desktop launcher with `.appikmin4` auto-load
- [x] Static `mission.pak` patch (dynamic goal text with zero lag)
- [x] PS5 / PS4 / Xbox / Nintendo in-game controller icons
- [x] Repetitive tutorial & dialogue skip
- [x] 215 real treasures (`real_treasures.json`) & 29 castaways (`real_castaways.json`)
- [x] `GiveTreasure` hook (`main + 0x1f03570`) & instant HUD Sparklium (`AddSparklium(..., 1)` + `AddOtakaraSparklium`)
- [x] 6 goals (`treasure_hunt`, `unlock_areas` with `area_goal_percentage`, `expand_field` + events `rescue_olimar`, `olimar_shipwreck`, `defeat_louie`)
- [x] 8 live individual Onions (`5` Pikmin each, optional `randomize_red_onion`, `save+0x290`) + `Glow Pikmin` for Night Expeditions
- [x] **Live progressive Flarlic** (`20 → 30 → … → 100` Pikmin, `save+0x368`)
- [x] AP Area Pass locking with `Requires AP Area Pass` / `Requiere Pase AP` in `mission.pak`
- [x] Native Pikmin 4-style toast banners (`P4NT1`) + **10 randomized chimes** with `1.2 s` cooldown
- [x] **Interactive Tracker Map** + logical accessibility (`Accessible` / `Blocked` / `Done`) + key-item badge strip
- [x] **Organized Options Creator** in 6 `OptionGroup`s (`grassFlowers`)
- [x] Live **Creaturesanity** (`GiveCreature`, `main + 0x1f04600`) with combat logic & live **rescues** (`GiveRescue`, `main + 0x1f03bb0`)
- [x] Tracker map auto-follow (`current-level.native` + `Follow zone` + live counters)
- [x] `v0.1.0-beta.6` pre-release
