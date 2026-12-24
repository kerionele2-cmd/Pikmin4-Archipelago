# Intercambio con el juego

El cliente escribe `items.json` y el adaptador del juego debe escribir `checks.json`. Cada archivo se reemplaza de forma atómica. El cliente ignora informes con una sesión distinta o IDs de ubicación desconocidos.

`items.json` contiene `schema_version`, `session` y `items`. La sesión contiene `seed`, `team` y `slot`. Cada elemento de `items` contiene `index`, `item`, `location`, `player` y `flags`. `index` es la posición en el historial recibido de AP. Los IDs de objetos se definen en `worlds/pikmin4/data.py`.

Ejemplo de `checks.json` para una sesión de prueba.

```json
{
  "schema_version": 1,
  "session": {"seed": "example", "team": 0, "slot": 1},
  "checked_locations": [1347109120],
  "goal": false
}
```

El adaptador debe copiar la sesión del archivo recibido y guardar el historial completo de comprobaciones por partida. El cliente vuelve a enviar comprobaciones al reconectar. La marca `goal` debe activarse solo al cumplir la condición de victoria implementada en el juego.

El adaptador debe guardar junto a la partida el siguiente índice de objeto pendiente y aplicar cada objeto una sola vez. Debe coordinar la actualización del índice con el guardado del efecto para evitar duplicados o pérdidas al cerrar el juego. El intercambio de archivos por sí solo no garantiza esa operación. El cliente actual publica el historial completo para permitir la recuperación tras una reconexión.

El simulador escribe comprobaciones, pero no aplica objetos al juego. El formato todavía puede cambiar antes de la primera versión jugable.

## Puente nativo para Pluckomp

El cliente también escribe `items.native` en UTF-8 con saltos de línea LF. La primera línea es `P4AP1`, la segunda contiene la sesión JSON y las restantes contienen `index item location player flags` separados por espacios.

Cuando el servidor proporciona datos de slot, el cliente escribe `catalog.json` con la sesión y los marcadores de tesoros seleccionados. Cada marcador incluye el ID de ubicación AP, mapa, posición e identificador de tesoro de Dandori.

`native/p4ap_bridge.h` expone `p4ap_read_items` y `p4ap_publish_checks`. El segundo escribe `checks.json`. El llamador debe suministrar la sesión obtenida del juego y el historial de comprobaciones de su partida. Las funciones están diseñadas para llamadas desde un solo hilo.

`python tools/install_native_bridge.py` copia el puente a `external/Pluckomp/runtime` si el checkout coincide con v0.4.0. El sistema de compilación de Pluckomp incluye los archivos C de ese directorio. La integración de tesoros y guardados reales sigue pendiente.

El estado de título observado por `runtime/game_state.c` comunica `Title Screen - First Boot`. Solo se activa si existe `P4AP_BRIDGE_DIR`.

El lanzador activa además `P4AP_APPLY_AREA_PASSES=1` en el proceso del juego. El adaptador experimental observa la actualización del controlador y activa el primer campamento de las áreas cuyos pases se hayan recibido. Admite pases individuales y progresivos. Usa la estructura de partida descrita en `runtime/debug_warp.c` de Pluckomp 0.4.0 para Pikmin 4 v2.0.0. Los cambios pueden quedar guardados al guardar la partida. No bloquea los desbloqueos de la historia original. La activación en una partida real aún requiere validación.

Los identificadores internos de las áreas siguen la tabla de [Pikmin Technical Knowledge Base](https://pikmintkb.com/wiki/Pikmin_4_identifiers). El orden de los pases sigue el orden de áreas del mundo AP.

El cliente combina las comprobaciones nativas con `manual-checks.json`, que escribe el tracker cuando el usuario envía una ubicación seleccionada. El archivo incluye la sesión para evitar mezclar partidas.

El adaptador lee el historial de recogidas del guardado. `locations.native` relaciona los identificadores del juego con las ubicaciones de la semilla. Los tesoros únicos del catálogo se pueden reconocer al cargar. Para los repetidos se necesita una nueva entrada del historial mientras la misma zona sigue activa y una sola coincidencia en esa zona. Los rescates solo se asignan automáticamente cuando hay un único marcador de rescate en la zona. Las ubicaciones ambiguas o sin datos suficientes requieren confirmación manual en el tracker. La detección en vivo de ubicaciones repetidas y rescates sigue pendiente de validar en una partida real.

Las llaves de cuevas, cebollas, Flarlic y habilidades aún no producen efectos en el juego. Los ajustes de Dandori no modifican los mapas que carga Pluckomp.

El lanzador crea `p4ap/checks.json` dentro del perfil de Pluckomp y pasa su ruta mediante `P4AP_JOURNAL_DIR`. El adaptador registra las comprobaciones observadas y publica el historial completo al cliente. Repetir una comprobación no la duplica. Un registro dañado o de otra sesión se conserva sin cambios. El registro pertenece al perfil AP y todavía no se sincroniza con cada guardado individual de Pikmin 4.

El lanzador activa un diagnóstico de solo lectura del esquema del guardado cargado. Si reconoce su estructura, escribe `save-layout.txt` en la carpeta de sesión. Puedes abrirla desde **Registro → Abrir carpeta de diagnóstico** mientras estás conectado. El archivo contiene nombres y tamaños de campos, sin valores del guardado. La estructura y su interpretación siguen pendientes de comprobar durante una partida real.

El lanzador crea perfiles separados por servidor, nombre y sesión. Los perfiles creados antes de este cambio permanecen en su carpeta original y no se migran automáticamente.

Para reconstruir el ejecutable de prueba en este equipo, ejecuta `py -3 tools/install_native_bridge.py` y después `py -3 tools/link_local_test.py --install "C:\Recomp Library\pluckomp"`. La segunda herramienta enlaza los objetos instalados en modo de solo lectura y escribe el resultado en `build/pluckomp-ap-test`.
