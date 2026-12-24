# Referencia de datos de Pikmin 4

Fuente [Pikmin-4-Datamining de Echocolat](https://github.com/Echocolat/Pikmin-4-Datamining), revisión `c1bd71243477ddfe4754f2b30fac2ee16eebbe5`. El checkout local está en `build/references/Pikmin-4-Datamining`. Los índices derivados están en `references/datamining/`.

## Qué contiene

| Fuente | Uso en el proyecto |
| --- | --- |
| `Maps` | Colocaciones de actores, transformaciones, cantidad de generación, actividad y condiciones exportadas. |
| `Map Info` | Resúmenes de ubicaciones preparados por el autor. Los índices propios conservan también la referencia al archivo de colocación. |
| `Enemy Data` y `Treasure Data` | Tablas de parámetros con identificadores internos y nombres de clase. Incluyen peso, valor y otros parámetros cuando existen. |
| `Localization` | Tablas de texto por idioma, con claves y marcas de formato. |
| `UI` | Imágenes extraídas. El índice registra rutas y dimensiones PNG para localizarlas. |
| `Scripts` y `Ready for spreadsheet` | Herramientas y resultados del autor que ayudan a interpretar los datos. |

El inventario cubre 16.241 archivos. Se indexaron 247 tablas de localización a partir de inglés estadounidense o de la tabla sin idioma cuando falta esa traducción. `placements.jsonl` contiene 8.253 generadores encontrados en archivos `AP_*_P_*` y `parameters.json` contiene 406 filas de parámetros. Un generador puede corresponder a decoración, sonido, una criatura, un objeto u otra entidad. La cantidad de generadores no equivale a la cantidad de checks.

## Cruce con Archipelago

`ap-crosswalk.json` conserva los IDs AP actuales y enlaza cada marcador a las colocaciones cercanas de la misma área o piso. El cruce usa una tolerancia de 0,2 unidades de coordenadas. Se filtran las variantes de día, noche y Olimar cuando el marcador las identifica. Los resultados de esta revisión son

| Resultado | Cantidad | Interpretación |
| --- | ---: | --- |
| `identity_and_position` | 519 | Coinciden la posición y el identificador de tesoro mediante el nombre de actor de la tabla de parámetros. |
| `spatial_unique` | 5.116 | Hay una sola colocación compatible por posición. Falta confirmar el tipo y el evento en ejecución. |
| `ambiguous` | 164 | Hay varias colocaciones compatibles. Se conservan todas para revisión. |
| `unmatched` | 2 | Dos candidatos a encuentro de `Area010/day.json` no tienen una criatura en esa posición en los datos exportados. Allí aparece un actor de pellet. |

Los IDs `debug_unique_id` se conservan como texto para evitar pérdida de precisión. Hay valores repetidos entre archivos, por lo que no sirven solos como identificadores globales. Para ubicar una colocación en la exportación se usan juntos `source` e `index`. El cruce no modifica las semillas ni confirma que el juego emita un evento con esos IDs.

## Condiciones y parámetros

`placements.jsonl` conserva posición, rotación, escala, cantidad, actividad, reaparición y condiciones de cada generador cuando están presentes. `conditions.json` resume los nombres de condiciones y apunta a ejemplos. Aparecen, entre otras, condiciones `QuestClear`, `NightAdventurePattern`, `MoreRescuerNumber` y `LessMaxPikminLimit`. Sus nombres orientan la investigación, pero su orden y evaluación requieren comprobar el código del juego.

`parameters.json` conserva las filas originales de las tablas de enemigos y tesoros con sus nombres de clase. Por ejemplo, `CHAPPY` usa `GChappy`, con `MaxLife` 1000 y peso mínimo 10 en esta exportación. `OTABOAT` usa `GOtaBoat`, con peso mínimo 12 y valor `Kira` 180. Estos valores ayudan a identificar objetos y evaluar requisitos de transporte. La dificultad y los modificadores de una partida pueden cambiar el comportamiento efectivo.

`files.jsonl` permite buscar recursos por ruta y conserva el identificador del contenido en Git. Para PNG incluye dimensiones. `localization-keys.jsonl` contiene claves por tabla y los idiomas disponibles. Algunas traducciones pueden tener claves distintas de la tabla de referencia.

`ui-images.jsonl` analiza las 7.947 imágenes de interfaz. Registra los límites de los píxeles visibles, cantidades de píxeles transparentes y opacos, y una paleta aproximada obtenida por muestreo. Los colores de la paleta usan cinco bits por canal. Las imágenes originales permanecen en el checkout de referencia.

## Primera misión

La tabla `Localization/MainMission` contiene `Main_05_Olimar_Parent` para el título y `Main_05_Olimar_Child_01_Info` para el texto del primer paso. La variante `es-419` coincide con la redacción de la captura del briefing. La variante `es` usa otra redacción. La clave de metadatos del texto es `f66f18a8761a46a79c6ddc76594e5ef1`.

Este dato ayuda a localizar el texto. La exportación de localización por sí sola no demuestra qué función lo carga ni cambia el texto dentro de Pluckomp. Para sustituirlo hay que confirmar el recorrido de carga y la versión del recurso en ejecución. El recurso de interfaz `WBP_ui_FirstMissionOrder` se estudia por separado mediante la exportación del usuario.

## Consultas

Desde la raíz del proyecto

```powershell
py -3 tools/lookup_datamining.py ap 1347113216
py -3 tools/lookup_datamining.py --limit 5 actor GOtaBoat
py -3 tools/lookup_datamining.py --limit 5 asset Madori
py -3 tools/lookup_datamining.py --limit 5 image Mission
py -3 tools/lookup_datamining.py text MainMission Main_05_Olimar_Child_01_Info --language es-419
```

La consulta de texto necesita el checkout local. Las demás consultan los índices derivados. Para reconstruirlos, clona la fuente en la ruta indicada, selecciona la revisión fijada y ejecuta

```powershell
py -3 tools/import_datamining_reference.py
```

El importador acepta `--source` para otra ruta y comprueba la revisión. Para actualizar la fuente hay que revisar el cambio de revisión y los resultados del cruce.

Para regenerar también las medidas de imágenes, instala Pillow en tu entorno y ejecuta `py -3 tools/index_datamining_images.py`.

## Cómo usar estos datos para modificar el juego

1. Localizar el actor y su piso, modo, posición y condiciones en las colocaciones.
2. Consultar sus parámetros y comprobar las alternativas de acceso en el juego. Las condiciones exportadas requieren interpretar sus tipos y referencias.
3. Identificar en Pluckomp el evento real de entrega, rescate o activación y observar su relación con el guardado.
4. Vincular ese evento con el ID AP estable. Resolver los casos ambiguos antes de activar la detección automática.
5. Validar la partida al guardar, cargar y reconectar. Las reglas de acceso necesitan pruebas de las rutas y capacidades efectivas.

La fuente no incluye todo el código del juego, sus funciones en ejecución ni una demostración de todas las rutas posibles. Los índices facilitan investigar esos puntos y no sustituyen su verificación en una partida.
