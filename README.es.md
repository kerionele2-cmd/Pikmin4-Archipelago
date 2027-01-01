<div align="center">

<img src="assets/title/archipelago-floral-preview.png" alt="Pikmin 4 Archipelago" width="380" />

# Pikmin 4 · Archipelago (Pluckomp)

**[English](README.md) · Español**

**Integración experimental de [Archipelago](https://archipelago.gg/) para [Pluckomp 0.4.0–0.4.3](https://github.com/TheDemandingNinja/Pluckomp/releases) (*Pikmin 4* v2.0.0 y v2.0.1)**

![Estado](https://img.shields.io/badge/estado-beta%20muy%20temprana-a7e05a?style=flat-square)
![Release](https://img.shields.io/badge/release-v0.1.0--beta.15-5ec4b6?style=flat-square)
![Archipelago](https://img.shields.io/badge/Archipelago-0.6.8-4f8ef7?style=flat-square)
![Pluckomp](https://img.shields.io/badge/Pluckomp-0.4.0%E2%80%930.4.3-f2c14e?style=flat-square)
![Tests](https://img.shields.io/badge/tests-69%2F69%20ok-6fe08b?style=flat-square)

</div>

> **Aviso importante (Beta muy temprana):** Este proyecto está en una fase **muy temprana** — muchas cosas podrían ni funcionar bien todavía, hay errores y funciones sin terminar. ¡Cualquier feedback o reporte de bugs se agradece!
>
> **Sin archivos del juego:** Este repositorio y sus releases **no contienen archivos del juego** (`romfs/`, `exefs/`, claves, `pluckomp-ap.exe`, `mission.pak`, `maps.*` ni `config.local.json`). Necesitas tu propia copia legal de *Pikmin 4* (**v2.0.0** o **v2.0.1**) y una instalación de **Pluckomp 0.4.0–0.4.3**.
>
> **Versiones soportadas:** Soporta automáticamente tanto **Pluckomp 0.4.0–0.4.2** (*Pikmin 4* **v2.0.0**, `v327680`) como **Pluckomp 0.4.3** (*Pikmin 4* **v2.0.1**, `v393216`): el compilador detecta tu versión instalada.

---

## Guía de instalación

### Qué necesitas
1. Tu propia copia legal de ***Pikmin 4* v2.0.0 o v2.0.1** extraída con **[Pluckomp 0.4.0–0.4.3](https://github.com/TheDemandingNinja/Pluckomp/releases)** (con las carpetas `work/extract/0100B7C00933A800/v327680` o `v393216` con `exefs` y `romfs`).
2. **Archipelago 0.6.8** *(solo para quien genera la seed — para jugar **no** hace falta carpeta de Archipelago ni Python externo)*.
3. Los archivos de la última versión en **[Releases](https://github.com/kerionele2-cmd/Pikmin4-Archipelago/releases/latest)**:
   - `Pikmin 4 Launcher.exe` (Windows)
   - `pikmin4.apworld` (para generar la seed / host)

---

### Instalación en Windows

1. **Descarga el lanzador y el repo:**
   - **Recomendado si aún necesitas compilar `pluckomp-ap.exe`:** Clona o descarga el código fuente (`git clone https://github.com/kerionele2-cmd/Pikmin4-Archipelago.git`) y coloca `Pikmin 4 Launcher.exe` dentro de esa carpeta (para que estén disponibles los scripts de `tools/`).
   - Si ya tienes tu `pluckomp-ap.exe` compilado, `Pikmin 4 Launcher.exe` funciona por sí solo.
2. **Abre `Pikmin 4 Launcher.exe`.**
   - Detecta el idioma automáticamente (`Español` en sistemas en español, **`English`** en cualquier otro). Puedes cambiarlo en **Ajustes → Idioma**, pulsar **Guardar ajustes** y reiniciar.
3. **Configura las 3 únicas rutas en Ajustes:**
   - Pulsa **Detectar desde carpeta de Pluckomp…** y elige la carpeta raíz de **Pluckomp (0.4.0–0.4.3)** (rellena `exefs` y `romfs`).
   - Si todavía no tienes `build/pluckomp-ap-test/pluckomp-ap.exe`, pulsa **Preparar Pluckomp AP** en **Herramientas** (requiere `tools/` del repo y las herramientas de compilación C de Pluckomp).
   - Comprueba que las 3 rutas (`Pluckomp AP`, `exefs`, `romfs`) estén en verde (`✓`). *(Ya **no** hace falta configurar rutas de `Archipelago` ni `Python de AP`: el cliente WebSocket está integrado.)*
   - *(Opcional)* Elige tus **iconos de mando en el juego** (**Nintendo / PS5 / PS4 / Xbox**).
   - Pulsa **Guardar ajustes**.

---

### Instalación en Linux

1. **Clona el repositorio** (mejor que bajar el `.zip` de la release para conservar el historial Git):
   ```bash
   git clone https://github.com/kerionele2-cmd/Pikmin4-Archipelago.git
   cd Pikmin4-Archipelago
   ```
2. **Ejecuta el lanzador:**
   ```bash
   sh "Start Pikmin AP.sh"
   ```
   *(Necesitas Python 3 con `tkinter` y `websockets`, por ejemplo `python3-tk` en Ubuntu/Debian o `tk` en Arch/CachyOS. `Start Pikmin AP.sh` también aplica `chmod +x` a `pluckomp_xlate` automáticamente.)*
3. **En Ajustes:**
   - Pulsa **Detectar desde carpeta de Pluckomp…** y elige la raíz de **Pluckomp** (`exefs` / `romfs`).
   - Pulsa **Preparar Pluckomp AP** en **Herramientas**. `tools/install_native_bridge.py` clona automáticamente `external/Pluckomp` si falta y enlaza `build/pluckomp-ap-test/pluckomp-ap`.
   - Pulsa **Guardar ajustes**.

> **Solución de problemas (Linux: mundo 3D en negro con HUD visible):** Verifica tus drivers Vulkan/Mesa, la caché de shaders y que `pluckomp_xlate` tenga permiso de ejecución (`chmod +x build/pluckomp-ap-test/pluckomp_xlate`).

---

### Crear y unirse a una partida

1. **Exporta tu YAML:** Abre **Opciones** en el lanzador (o usa `examples/Pikmin4.yaml` / `examples/keiron-test.yaml`), ajusta las opciones y pulsa **Exportar YAML**.
2. **Genera la seed:** Copia `pikmin4.apworld` en `custom_worlds/` de **Archipelago 0.6.8** (o súbelo donde alojes la generación), agrega tu `.yaml` y crea la sala.
3. **Entra a jugar:**
   - Ve a **Jugar** → **Abrir .appikmin4** y selecciona el archivo `.appikmin4` de tu sala.
   - El lanzador completa **Servidor**, **Slot** y **Seed** y genera tu parche local `mission.pak` (sin tocar tu `romfs` original).
   - Pulsa **▶ Iniciar sesión** arriba a la derecha.

---

## Qué funciona hoy en el juego (Estado real)

El Option Creator marca cada opción con etiquetas (**`NUEVO`**, **`PARCIAL`**, **`SOLO LÓGICA`** y **`WIP`** en Dandori) para que ningún beta tester se confunda:

| Estado | Funciones |
| --- | --- |
| **Implementado en el juego** | Pases de área (`save+0xb00`), `area_goal_percentage`, `creature_activity` (`easy/normal/hard`), 7 cebollas extra + `randomize_red_onion` opcional (**5 Pikmin** cada una en `save+0x290`), **Flarlic** progresivo (`20 → 100` en `save+0x368`), **`oatchi_logic` (`Oatchi Rush` bloqueado/desbloqueado en vivo en `owner+0x14d0` y `save+0x0100`)**, los 6 objetivos (`treasure_hunt`, `unlock_areas`, `expand_field`, `rescue_olimar`, `olimar_shipwreck`, `defeat_louie`), `GiveTreasure` + Lustronio instantáneo en el HUD (`AddSparklium(..., 1)`), 10 sonidos aleatorios (`P4NT1`), reglas de distribución de ítems. |
| **Parcial (`PARCIAL`)** | `include_caves` / `individual_cave_keys` (los checks funcionan; la entrada a cuevas aún no se bloquea), `rescue_logic` (detecta rescates; aún no bloquea funciones del campamento), `creaturesanity` / `encounter_checks` (asigna un check libre del nivel en vez de instancia exacta), `include_olimar`, `include_command_post`, `surface_treasures`. |
| **Solo lógica / Tracker (`SOLO LÓGICA`)** | `include_night` y `Glow Pikmin`, `exploration_checks`, `wild_pikmin_checks`, `breakable_checks`, `mechanism_checks`, `discovery_checks`. |
| **Randomizador de mapas (`WIP`)** | Las 69 opciones de **Dandori** requieren `build/p4asset-work/P4UassetEditor` + `Node.js` al construir `.appikmin4`; sin ellos se omite `maps.utoc`/`maps.ucas` y solo se genera `mission.pak`. |

---

## Características principales

- **Cliente WebSocket integrado** (`client/standalone_client.py`): juega directo con `Pikmin 4 Launcher.exe`, sin carpeta de Archipelago ni Python externo.
- **Option Creator reconstruido desde cero** (`tools/unified_randomizer.py`): rail lateral de 9 categorías, buscador en vivo, pills de presets (`AP Equilibrado`, `Caótico`, `Vanilla`, `Restablecer`), barra de resumen y advertencias, switches tipo *toggle*, sliders/steppers y editor de pesos en modo oscuro.
- **Español e inglés completos** (`tools/i18n.py`, `tools/i18n_options.py`): autodetección por idioma del sistema (`en` por defecto fuera de sistemas en español) y esquema `.apworld` 100% en inglés para el WebHost.
- **Tracker con mapa interactivo**: vistas `Lista` y `Mapa` con 5,801 coordenadas reales, barra de ítems clave (8 cebollas, Glow, Oatchi, 4 rescates, Flarlic/Cap), estados `Accesible` / `Bloqueada` / `Hecha`, doble clic para centrar en el mapa y `Seguir zona` (`current-level.native`).
- **Iconos de mando y tarjeta de misión**: cambio entre **Nintendo / PS5 / PS4 / Xbox** y parche estático `mission.pak`.
- **Rendimiento y pruebas**: caché por `mtime` y tamaño en `native/p4ap_boot.c`, compilación `-O3 -DNDEBUG` y `45/45` pruebas unitarias pasando en CI de Windows y Linux.

---

## Estructura del repositorio

| Carpeta | Contenido |
| --- | --- |
| `worlds/pikmin4/` | Mundo de Archipelago (`Pikmin4World`), catálogos reales de tesoros y náufragos, y esquema en inglés. |
| `client/` | Cliente WebSocket integrado (`standalone_client.py`), adaptador `CommonClient` y puente atómico (`bridge.py`). |
| `native/` | Adaptador C y hooks para el runtime de Pluckomp 0.4.0 (`p4ap_boot.c`, `p4ap_maps.h`). |
| `tools/` | Lanzador GUI, Option Creator, parches `.pak` / IoStore, i18n y empaquetador. |
| `assets/` | Icono del lanzador y arte floral del logo de Archipelago. |
| `tests/` | Suite de pruebas unitarias (`unittest`, 45/45 ok). |
| `docs/` | Notas técnicas del puente, lógica, Dandori y hoja de ruta. |

---

## Desarrollo y pruebas

```powershell
# Compilar dist/pikmin4.apworld
py -3 tools/build_world.py

# Ejecutar pruebas unitarias
py -3 -m unittest discover -s tests -v

# Compilar Pikmin 4 Launcher.exe (requiere PyInstaller + websockets en el venv del launcher)
.\build\launcher-venv\Scripts\python.exe tools/build_launcher.py
```

---

## Declaración de uso de IA

La mayor parte del código de este repositorio (el `.apworld` en Python, el lanzador GUI, el cliente WebSocket, los hooks en C para Pluckomp, las pruebas y la documentación) fue **escrita con IA (Gemini / Antigravity)** bajo dirección paso a paso del mantenedor — **no** es solo autocompletado ligero. El mantenedor define las funciones y el diseño, ejecuta las compilaciones y pruebas automatizadas, prueba los cambios directamente en el juego con partidas reales, recoge logs/capturas y dirige cada corrección (no es generación ciega sin supervisión). Todo el código es abierto para revisión.

---

## Licencia y avisos de terceros

Este proyecto está licenciado bajo la [Licencia MIT](LICENSE).
La integración con el runtime de Pluckomp sigue la licencia MIT de Pluckomp — consulta [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
