<div align="center">

<img src="assets/title/archipelago-floral-preview.png" alt="Pikmin 4 Archipelago" width="380" />

# Pikmin 4 · Archipelago (Pluckomp)

**English · [Español](README.es.md)**

**Experimental [Archipelago](https://archipelago.gg/) integration for [Pluckomp 0.4.0–0.4.3](https://github.com/TheDemandingNinja/Pluckomp/releases) (*Pikmin 4* v2.0.0 & v2.0.1)**

![Status](https://img.shields.io/badge/status-very%20early%20beta-a7e05a?style=flat-square)
![Release](https://img.shields.io/badge/release-v0.1.0--beta.15-5ec4b6?style=flat-square)
![Archipelago](https://img.shields.io/badge/Archipelago-0.6.8-4f8ef7?style=flat-square)
![Pluckomp](https://img.shields.io/badge/Pluckomp-0.4.0%E2%80%930.4.3-f2c14e?style=flat-square)
![Tests](https://img.shields.io/badge/tests-69%2F69%20passing-6fe08b?style=flat-square)

</div>

> **Important notice (Early Beta):** This project is in a **very early beta** — many features are unfinished and some things may not work properly yet. Feedback and bug reports are very welcome!
>
> **No game files included:** This repository and its releases **do not contain any game files** (`romfs/`, `exefs/`, keys, `pluckomp-ap.exe`, `mission.pak`, `maps.*`, or `config.local.json`). You must supply your own legal copy of *Pikmin 4* (**v2.0.0** or **v2.0.1**) and an existing **Pluckomp 0.4.0–0.4.3** installation.
>
> **Supported versions:** Both **Pluckomp 0.4.0–0.4.2** (*Pikmin 4* **v2.0.0**, `v327680`) and **Pluckomp 0.4.3** (*Pikmin 4* **v2.0.1**, `v393216`) are supported automatically — the builder detects your installed version!

---

## Installation Guide

### What You Need
1. Your own legal dump of ***Pikmin 4* v2.0.0 or v2.0.1** extracted via **[Pluckomp 0.4.0–0.4.3](https://github.com/TheDemandingNinja/Pluckomp/releases)** (so you have `work/extract/0100B7C00933A800/v327680` or `v393216` with `exefs` and `romfs`).
2. **Archipelago 0.6.8** *(only needed for the host generating the multiworld seed — players joining a room do **not** need an Archipelago install or external Python!)*.
3. Latest release files from **[Releases](https://github.com/kerionele2-cmd/Pikmin4-Archipelago/releases/latest)**:
   - `Pikmin 4 Launcher.exe` (Windows)
   - `pikmin4.apworld` (for seed generation / host)

---

### Windows Setup

1. **Get the launcher:**
   - Just download `Pikmin 4 Launcher.exe` from **[Releases](https://github.com/kerionele2-cmd/Pikmin4-Archipelago/releases/latest)** and place it in its own folder. You do **not** need to clone the repository, install Python, or install Git.
2. **Open `Pikmin 4 Launcher.exe`.**
   - It automatically selects **English** on non-Spanish OS locales and **Español** on Spanish locales. You can switch anytime in **Settings → Language**, click **Save settings**, and restart.
3. **Configure the 3 required paths in Settings:**
   - Click **Detect from Pluckomp folder…** and choose your **Pluckomp (0.4.0–0.4.3)** root folder (this auto-fills `exefs` and `romfs`).
   - Click **Prepare Pluckomp AP** under **Tools** — the launcher automatically builds `build/pluckomp-ap-test/pluckomp-ap.exe` using your installed Pluckomp toolchain (no extra downloads needed).
   - Verify all 3 paths (`Pluckomp AP`, `exefs`, `romfs`) show green (`✓`). *(You do **not** need an `Archipelago` or `AP Python` path — the WebSocket client is built in.)*
   - *(Optional)* Select your **in-game controller icons** (**Nintendo / PS5 / PS4 / Xbox**).
   - Click **Save settings**.

---

### Linux Setup

1. **Clone the repository** (recommended over downloading a release ZIP so Git metadata stays intact):
   ```bash
   git clone https://github.com/kerionele2-cmd/Pikmin4-Archipelago.git
   cd Pikmin4-Archipelago
   ```
2. **Run the launcher:**
   ```bash
   sh "Start Pikmin AP.sh"
   ```
   *(Make sure Python 3 with `tkinter` and `websockets` is installed — e.g. `python3-tk` on Ubuntu/Debian or `tk` on Arch/CachyOS. `Start Pikmin AP.sh` also runs `chmod +x` on `pluckomp_xlate` automatically.)*
3. **In Settings:**
   - Click **Detect from Pluckomp folder…** and pick your **Pluckomp** root folder (`exefs` / `romfs`).
   - Click **Prepare Pluckomp AP** under **Tools**. `tools/install_native_bridge.py` automatically clones `external/Pluckomp` if it is missing and links `build/pluckomp-ap-test/pluckomp-ap`.
   - Click **Save settings**.

> **Troubleshooting (Linux black 3D world with intact 2D HUD):** Verify your Vulkan/Mesa drivers, shader cache, and that `pluckomp_xlate` is executable (`chmod +x build/pluckomp-ap-test/pluckomp_xlate`).

---

### Creating & Joining a Multiworld Seed

1. **Generate a YAML:** Open **Options** in the launcher (or use `examples/Pikmin4.yaml` / `examples/keiron-test.yaml`), pick your preset and settings, and click **Export YAML**.
2. **Generate the seed:** Place `pikmin4.apworld` inside `custom_worlds/` of **Archipelago 0.6.8** (or upload it where your group hosts generation), add your `.yaml`, and generate the room.
3. **Join and play:**
   - Go to **Play** → **Open .appikmin4** and select the `.appikmin4` file from your room page.
   - The launcher auto-fills **Server**, **Slot**, and **Seed** and builds your local `mission.pak` patch (leaving your original `romfs` untouched).
   - Click **▶ Start session** in the top-right corner!

---

## What Works In-Game Right Now (Status Overview)

The Option Creator marks every option with live status badges (**`NEW`**, **`PARTIAL`**, **`LOGIC ONLY`**, and Dandori **`WIP`**) so beta testers know exactly what to expect:

| Status | Features |
| --- | --- |
| **Implemented in-game** | Area Pass locks/unlocks (`save+0xb00`), `area_goal_percentage`, `creature_activity` (`easy/normal/hard`), 7 extra Onions + optional `randomize_red_onion` (live **5 Pikmin** each in `save+0x290`), progressive **Flarlic** (`20 → 100` cap in `save+0x368`), **`oatchi_logic` (`Oatchi Rush` live lock/unlock in `owner+0x14d0` & `save+0x0100`)**, all 6 goal triggers (`treasure_hunt`, `unlock_areas`, `expand_field`, `rescue_olimar`, `olimar_shipwreck`, `defeat_louie`), `GiveTreasure` + instant HUD Sparklium (`AddSparklium(..., 1)`), 10 randomized toast chimes (`P4NT1`), item placement rules. |
| **Partial (`PARTIAL`)** | `include_caves` / `individual_cave_keys` (checks work; cave entrances not physically locked yet), `rescue_logic` (checks detected; camp unlocks not blocked yet), `creaturesanity` / `encounter_checks` (awards a free check per level rather than exact instance), `include_olimar`, `include_command_post`, `surface_treasures`. |
| **Logic / Tracker only (`LOGIC ONLY`)** | `include_night` & `Glow Pikmin`, `exploration_checks`, `wild_pikmin_checks`, `breakable_checks`, `mechanism_checks`, `discovery_checks`. |
| **Map Randomizer (`WIP`)** | All 69 **Dandori** options require `build/p4asset-work/P4UassetEditor` + `Node.js` when building `.appikmin4`; without them, `maps.utoc`/`maps.ucas` are skipped and only `mission.pak` is generated. |

---

## Key Features

- **Standalone built-in WebSocket AP client** (`client/standalone_client.py`): play directly with just `Pikmin 4 Launcher.exe` — no Archipelago source tree or external Python required.
- **Rebuilt Option Creator** (`tools/unified_randomizer.py`): 9-category dark studio rail, live search, preset pills (`Balanced AP`, `Chaos`, `Vanilla`, `Reset`), live summary chips & risk warnings, custom Canvas toggle switches, sliders/steppers, and dark Creature Weights editor.
- **Full EN / ES localization** (`tools/i18n.py`, `tools/i18n_options.py`): OS locale auto-detection (`en` default outside Spanish locales), plus a 100% English `.apworld` WebHost schema (`dandori_options.json`).
- **Interactive Tracker Map**: `List` and `Map` views across 5,801 real coordinates, key-item badge strip (8 Onions, Glow, Oatchi, 4 rescues, Flarlic/Cap), `Accessible` / `Blocked` / `Done` states, double-click jump-to-map, and `Follow zone` auto-tracking (`current-level.native`).
- **In-game controller icons & mission card**: **Nintendo / PS5 / PS4 / Xbox** prompt swapper and static `mission.pak` objective card.
- **Performance & stability**: portable `mtime` + size caching in `native/p4ap_boot.c`, `-O3 -DNDEBUG` runtime builds, and `45/45` unit tests passing on Windows & Linux CI.

---

## Repository Structure

| Folder | Contents |
| --- | --- |
| `worlds/pikmin4/` | Archipelago world (`Pikmin4World`), real treasure/castaway catalogs, and English option schema. |
| `client/` | Built-in WebSocket client (`standalone_client.py`), `CommonClient` adapter, and atomic bridge (`bridge.py`). |
| `native/` | C adapter and hooks for the Pluckomp 0.4.0 runtime (`p4ap_boot.c`, `p4ap_maps.h`). |
| `tools/` | Desktop launcher GUI, Option Creator, `.pak` / IoStore patchers, i18n, and packager. |
| `assets/` | Launcher icon and floral Archipelago title art. |
| `tests/` | Unit test suite (`unittest`, 45/45 passing). |
| `docs/` | Technical notes on bridge, logic, Dandori, and roadmap. |

---

## Development & Testing

```powershell
# Build dist/pikmin4.apworld
py -3 tools/build_world.py

# Run unit tests
py -3 -m unittest discover -s tests -v

# Build Pikmin 4 Launcher.exe (requires PyInstaller + websockets in launcher venv)
.\build\launcher-venv\Scripts\python.exe tools/build_launcher.py
```

---

## AI Use Disclosure

Most of the code in this repository (the Python `.apworld`, launcher GUI, WebSocket client, C hooks for Pluckomp, tests, and docs) was **written with AI (Gemini / Antigravity)** under step-by-step maintainer direction — this is **not** just light autocomplete. The maintainer defines the features and architecture, runs builds and automated tests, tests changes directly in-game on real saves, captures logs/screenshots, diagnoses bugs, and directs every fix (not unsupervised one-shot vibe coding). Everything is open-source in this repository for full audit.

---

## License & Third-Party Notices

This project is licensed under the [MIT License](LICENSE).
Pluckomp runtime integration is governed by Pluckomp's MIT License — see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
