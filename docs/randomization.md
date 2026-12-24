# Alcance de la aleatorización

La referencia de diseño es la [documentación del randomizador de Dandori Desktop](https://github.com/Chagrilled/P4-DandoriDesktop/blob/master/docs/randomiser.md). Sus categorías permiten separar tesoros, enemigos, portales, objetos, cebollas y parámetros de juego.

Se descargó una copia de referencia en `external/DandoriDesktop` (commit `69df427`). La selección de tesoros de Dandori separa las piezas de héroe y omite ciertos tesoros problemáticos. El diseño del AP deberá conservar estas distinciones al incorporar ubicaciones reales. Archipelago decidirá las asignaciones entre jugadores mediante su propia lógica de generación.

Para el AP proponemos empezar con tesoros y objetos de progreso. Los enemigos, portales, peligros, cantidades de criaturas, precios y estadísticas se conservarán inicialmente. Las modificaciones adicionales se considerarán opcionales cuando se puedan verificar sus requisitos de progreso.

El APWorld contiene 519 marcadores candidatos de Dandori. Cada registro conserva su identificador de tesoro, mapa y posición. Hay 90 marcadores exteriores principales, 22 de Olimar, 404 de cuevas y 3 del puesto de rescate.

`area_scope` limita las áreas principales a `first_two`, `first_three` o `all_areas`. El valor predeterminado es `first_three`. `include_olimar`, `include_caves` e `include_command_post` activan los grupos adicionales y están desactivados por defecto. Olimar sigue el filtro de áreas. Las cuevas se incluyen todas al activar su opción.

Los pases de área son provisionales. Las cuevas comparten un único pase experimental, pendiente de sustituir por sus requisitos reales. Los marcadores pueden incluir variantes y todavía requieren validación de accesibilidad. No se incluyen caídas de enemigos.

El puente actual solo comunica la pantalla de título. Archipelago puede asignar objetos a las ubicaciones de tesoros del catálogo. La detección de sus entregas y la aplicación de objetos recibidos dentro del juego siguen pendientes. Dandori Desktop aporta los datos de referencia y todavía no se ha integrado su editor de archivos.
