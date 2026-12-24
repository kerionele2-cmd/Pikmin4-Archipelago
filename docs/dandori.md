# Pikmin 4 AP Randomizer

El editor reúne las reglas de Archipelago y los ajustes del generador de mapas en una misma ventana. El generador reutiliza el código de Dandori Desktop de Chagrilled y sus colaboradores bajo licencia MIT. Los créditos originales se conservan en la copia del proyecto.

El lanzador incluye los ajustes del randomizador de [Dandori Desktop](https://gamebanana.com/tools/15843), con límites de estadísticas y un editor de pesos. Conserva sus identificadores internos y permite importar o exportar un preset JSON.

**Perfil AP recomendado** restablece el preset del mapa a valores conservadores. Mantiene las rutas, cebollas y Flarlic iniciales del modelo AP y desactiva los cambios de objetos y tesoros. Puedes modificar los valores después. Las partidas guardadas conservan sus ajustes hasta que pulses ese botón.

## Cómo se traducen las opciones

| Opciones | Tratamiento en AP |
| --- | --- |
| Criaturas, cantidades, generadores y caídas | Habilitan encuentros cuando se aleatorizan criaturas o sus caídas. Las reapariciones no crean ubicaciones nuevas. |
| Tesoros y peso de tesoros | Los tesoros mantienen sus ubicaciones AP. El peso modifica el mapa generado y puede cambiar su accesibilidad. |
| Objetos, caídas y material | Los cambios activan categorías candidatas de objetos rompibles, mecanismos, descubrimientos y exploración. |
| Portales, salidas y Pikmin permitidos | Los portales activan mecanismos y exploración. Las rutas físicas aleatorias aún no se incorporan a la topología AP. |
| Cebollas y Flarlic | Sus desbloqueos se configuran en Archipelago. Cambiar las cebollas o los Flarlic iniciales en el mapa puede desajustarlos. |
| Estadísticas, pesos, tienda, noche y reaparición | Modifican parámetros del mapa. Por sí solos no crean ubicaciones AP. Los pesos regulan la frecuencia de criaturas. |

Los límites de estadísticas se expresan en porcentajes entre 0 y 200. El mínimo no puede superar al máximo. En pesos, 0 excluye una criatura y 1 es el valor habitual. Se requiere al menos un candidato en los conjuntos usados de jefes y noche.

## Archipelago

- **Exploración** añade descubrimientos de entradas, puentes, géiseres y pilas de materiales de los mapas diurnos seleccionados.
- **Pikmin salvajes** añade hallazgos de cuevas y del relato de Olimar cuando esas categorías están habilitadas. Las cuevas conservan sus requisitos de área y llave.
- El lanzador incluye el preset en el YAML. El servidor necesita el APWorld 1.2.0 para transmitirlo. Al conectarte, pulsa **Cargar de sala AP**.

Los descubrimientos se comunican manualmente desde el tracker. No hay detección automática de estos eventos en Pluckomp.

## Generación de mapas

En **Opciones**, las pestañas del mismo editor muestran Archipelago, Criaturas, Tesoros, Objetos y General. Cada ajuste muestra su descripción al pasar el cursor. Importa o exporta los valores con los botones del editor.

Selecciona la carpeta de JSON extraídos que contiene `Maps/Main/Area`, `Core` y `Placeables`. Pulsa **Generar mapas**. El proceso crea una copia en `build/map-runs` y ejecuta el generador en segundo plano. Los archivos originales se conservan. Los detalles de errores se guardan en `build/map-generation.log`.

Los ajustes viajan con la sala AP cuando está activada la opción correspondiente. Los mapas generados aún no se cargan automáticamente en Pluckomp. El generador usa aleatoriedad propia y dos ejecuciones pueden producir mapas distintos.

La lógica AP conserva su topología de áreas y cuevas. Aleatorizar portales, cebollas o cantidades puede invalidar esa lógica. Los cambios de caídas de puertas y las sustituciones forzadas en cuevas pueden provocar fallos, según el proyecto original.

## Reconstrucción

La copia preparada reside en `build/dandori-runner`. El script `py -3 tools/dandori_runner.py` prepara las dependencias. Requiere Node.js, npm y la copia de referencia de Dandori en `external/DandoriDesktop`.

## Checks adicionales de Archipelago

En **Opciones**, configura criaturas, tesoros y objetos en sus pestañas. Los checks opcionales se deducen automáticamente de los ajustes del mapa. El tracker permite filtrar por categoría y área. El catálogo ofrece 4.937 posiciones candidatas de los mapas de referencia. Solo se incluyen las áreas y modos habilitados. Las cuevas usan sus accesos AP y la noche requiere la lógica de historia.

Cada posición cuenta una sola vez. Las caídas y reapariciones no crean checks adicionales. Las posiciones conservan identificadores estables aunque cambie el contenido del randomizador. La lógica modela los accesos de área y cueva, y propone acceso con las cebollas amarilla o de hielo para las puertas correspondientes cuando se conservan las puertas y está activa la historia. Otras rutas y habilidades siguen siendo experimentales.

Activar estas categorías puede añadir miles de ubicaciones. El objetivo de Treasure Token conserva su cálculo anterior para evitar que estos checks inflen la cantidad requerida.

El cliente proporciona las posiciones seleccionadas en `catalog.json` como `world_checks`. El tracker permite enviar ubicaciones manualmente. Pluckomp todavía no detecta automáticamente estos eventos. Los cambios físicos y las rutas aleatorias del generador aún no se sincronizan con la lógica AP.

Usa el APWorld 1.2.0 de `dist/pikmin4.apworld` para generar la partida. El servidor que genere la sala debe tener esta versión del mundo disponible.

## Selección automática de checks

Los encuentros se incluyen cuando se aleatorizan criaturas o sus caídas. Los objetos rompibles dependen de la aleatorización de objetos, sus caídas o las pilas de materiales. Los mecanismos y las rutas dependen de objetos o portales. Los descubrimientos del entorno dependen de objetos. Los Pikmin salvajes se incluyen cuando se aleatorizan sus restricciones o cebollas.

Los tesoros habituales y el contenido de historia mantienen sus reglas de áreas y modos. El lanzador exporta `auto_checks: true`. Los YAML antiguos pueden conservar sus opciones manuales dejando `auto_checks` desactivado.

## Dependencias de configuración

Los controles secundarios se desactivan cuando su opción principal está apagada. Al pasar el cursor se muestra la dependencia. Por ejemplo, la probabilidad de caída de objetos requiere activar las caídas adicionales. Los valores desactivados se normalizan al guardar o generar.

El lanzador valida límites numéricos y avisa antes de generar mapas con portales aleatorios, cambios forzados en cuevas, caídas de puertas o cambios de cebollas y Flarlic que puedan divergir de la lógica de historia. La topología AP aún no incorpora los destinos físicos aleatorios de los portales.

## Fuentes

- [Documentación del randomizador de Dandori Desktop](https://github.com/Chagrilled/P4-DandoriDesktop/blob/master/docs/randomiser.md)
- [API de mundos de Archipelago](https://github.com/ArchipelagoMW/Archipelago/blob/main/docs/world%20api.md)
