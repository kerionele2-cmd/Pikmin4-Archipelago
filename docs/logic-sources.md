# Fuentes de lógica

Las reglas de áreas y cuevas se basan en el catálogo de Dandori y las páginas de Pikipedia de [Sun-Speckled Terrace](https://www.pikminwiki.com/Sun-Speckled_Terrace), [Blossoming Arcadia](https://www.pikminwiki.com/Blossoming_Arcadia), [Serene Shores](https://www.pikminwiki.com/Serene_Shores), [Hero's Hideaway](https://www.pikminwiki.com/Hero%27s_Hideaway), [Giant's Hearth](https://www.pikminwiki.com/Giant%27s_Hearth) y [Primordial Thicket](https://www.pikminwiki.com/Primordial_Thicket).

Las llaves y los pases son abstracciones opcionales para AP. Con `story_logic` se añaden marcadores de cebollas, Flarlic y rescates del catálogo de Dandori. También se añaden los 14 tesoros de superficie de Sun-Speckled Terrace descritos por Pikipedia, todavía sin coordenadas verificadas.

## Reglas incorporadas

- [Flarlic](https://www.pikminwiki.com/Flarlic) aumenta la capacidad de 20 a 100 en incrementos de 10 en dificultad normal. `expand_field` exige ocho copias y activa la lógica de historia.
- [Oatchi](https://www.pikminwiki.com/Oatchi) obtiene el salto tras rescatar a Russ. Aquiferous Summit e Industrial Maze requieren ese rescate en el modelo.
- [Temporal Mechanism](https://www.pikminwiki.com/Temporal_Mechanism) requiere el objeto AP `Oatchi Rush`. Es una abstracción opcional de una habilidad disponible desde el inicio del juego.
- [Unfloatable Boat](https://www.pikminwiki.com/Unfloatable_Boat) usa `Blue Onion` como requisito conservador de acceso a Pikmin azules.
- [Yonny](https://www.pikminwiki.com/Yonny) y las [expediciones nocturnas](https://www.pikminwiki.com/Night_expedition) se representan mediante objetos de rescate. El modelo exige Russ, Dingo, Yonny y un leafling para las dos comprobaciones nocturnas.

Los objetos de historia se distribuyen por AP y representan capacidades desbloqueadas. Los marcadores de rescate no identifican al personaje asignado. El modelo aún no cubre los umbrales reales de Sparklium, todas las alternativas con Pikmin salvajes, las restricciones de cada tesoro ni todos los rescates. Los marcadores de Dandori pueden estar incompletos.

La lógica nocturna de Rugged Scaffold omite el orden obligatorio de las primeras dos expediciones. La aplicación de objetos y la detección de estos eventos en Pluckomp siguen pendientes.
