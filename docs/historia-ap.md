# Contenido de historia

En Opciones → Archipelago → Contenido de historia puedes activar cada grupo por separado. Al pasar el cursor sobre un ajuste se muestran sus efectos y referencias.

| Ajuste | Efecto en el modelo AP |
| --- | --- |
| Cebollas | Añade desbloqueos y ubicaciones de cebollas. Se modelan requisitos para Unfloatable Boat y algunas puertas conservadas. |
| Flarlic | Añade ocho Flarlic y sus ubicaciones. El objetivo de ampliar el límite activa este grupo. |
| Rescates | Añade objetos de rescate para Russ, Dingo, Yonny y una hoja. El orden real de los rescates sigue pendiente de modelar. |
| Habilidades de Oatchi | Añade Oatchi Rush y lo exige para Temporal Mechanism. Otras habilidades siguen pendientes. |
| Expediciones nocturnas | Añade dos comprobaciones nocturnas y activa Rescates. El modelo exige los cuatro objetos de rescate. |
| Tesoros de superficie | Añade 14 marcadores experimentales de Sun-Speckled Terrace. Falta verificar sus posiciones en el juego. |

En YAML, establece `story_components: true` para usar los seis ajustes individuales (`onion_logic`, `flarlic_logic`, `rescue_logic`, `oatchi_logic`, `include_night`, `surface_treasures`). Los YAML antiguos que solo usan `story_logic` conservan el comportamiento agrupado.

Las reglas describen el modelo de generación. La detección automática de estas ubicaciones y la aplicación de desbloqueos en Pluckomp siguen siendo experimentales.

## Referencias

- [Cebollas](https://www.pikminwiki.com/Onion)
- [Flarlic](https://www.pikminwiki.com/Flarlic)
- [Rescates](https://www.pikminwiki.com/Rescues) y [Yonny](https://www.pikminwiki.com/Yonny)
- [Expediciones nocturnas](https://www.pikminwiki.com/Night_expedition)
- [Temporal Mechanism](https://www.pikminwiki.com/Temporal_Mechanism)
- [Sun-Speckled Terrace](https://www.pikminwiki.com/Sun-Speckled_Terrace)
