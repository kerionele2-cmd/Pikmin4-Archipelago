# Distribución de objetos AP

En **Opciones → Archipelago → Distribución de objetos** se configura cada familia por separado.

| Familia | Contenido |
| --- | --- |
| Pases | Accesos individuales o progresivos a las áreas |
| Llaves | Acceso común a cuevas o llaves individuales |
| Historia | Cebollas, Flarlic, rescates y habilidad de Oatchi cuando la historia está activa |
| Treasure Token | Tokens del objetivo de tesoros |

Cada familia ofrece **anywhere** (cualquier mundo), **local** (solo tu mundo) y **other** (solo otros jugadores). **inherit** conserva la opción antigua `randomizer` para que los YAML anteriores sigan funcionando. El valor antiguo `local_progression` coloca pases, llaves e historia localmente y deja los tokens disponibles para cualquier mundo.

La opción `other` requiere al menos dos jugadores. Las restricciones adicionales `local_items` y `non_local_items` de Archipelago se respetan y los conflictos explícitos producen un error. Los objetos de familias desactivadas no se añaden a la partida.

Ejemplo para YAML

```yaml
Pikmin 4:
  pass_placement: local
  key_placement: other
  story_placement: anywhere
  token_placement: anywhere
```

## Referencias consultadas

- [A Link to the Past](https://archipelago.gg/games/A%20Link%20to%20the%20Past/weighted-options) separa llaves pequeñas, grandes, mapas y brújulas, con distintos alcances.
- [Ocarina of Time](https://archipelago.gg/games/Ocarina%20of%20Time/weighted-options) distingue llaves de mazmorra, del escondite y de jefe.
- [Stardew Valley](https://archipelago.gg/games/Stardew%20Valley/player-options) separa progresión de herramientas, edificios, habilidades y opciones de ubicaciones.
- [Hollow Knight](https://archipelago.gg/games/Hollow%20Knight/info/en) explica cómo los grupos elegidos determinan los objetos que pueden viajar entre mundos.
- [Super Metroid](https://archipelago.gg/games/Super%20Metroid/weighted-options) documenta el equilibrio de progresión y las reglas comunes de accesibilidad.
- [Guía avanzada de Archipelago](https://archipelago.gg/tutorial/Archipelago/advanced_settings_en) define las restricciones locales y no locales y su uso en YAML.

Los modos propios de mazmorra de Zelda requieren ubicaciones de origen verificadas. El catálogo actual de Pikmin 4 no modela ubicaciones nativas para cada pase o llave, así que esas modalidades aún no están disponibles.
