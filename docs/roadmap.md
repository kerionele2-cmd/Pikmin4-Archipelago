# Plan para Pluckomp

La copia de referencia está en `external/Pluckomp`, fijada en `v0.4.0` (`d765b7c`). Es un checkout independiente en estado detached HEAD. Se excluye del repositorio principal.

1. Usar Pluckomp 0.4.0 como versión objetivo y confirmar qué zonas y eventos funcionan en ella. El proyecto de Pluckomp se encuentra en desarrollo.
2. Definir comprobaciones reales, por ejemplo tesoros entregados y rescates, con identificadores estables y condiciones observables.
3. Documentar los requisitos reales de acceso y sustituir los pases provisionales por objetos y reglas que tengan efecto en el juego.
4. Implementar en Pluckomp el adaptador de `bridge.md`, incluida la persistencia por partida y la aplicación de objetos recibidos.
5. Probar entrega de objetos, reconexión, carga de partida, cambios de slot y victoria con una partida local de AP.
6. Ampliar el catálogo y probar partidas multiworld completas antes de distribuir una versión jugable.

Se verificó el recorrido del evento de pantalla de título hasta un servidor AP local y la recepción de un objeto en el cliente. La compilación instala también un adaptador experimental que activa campamentos según los pases recibidos. Su efecto durante una partida real sigue pendiente de validación. El tracker permite enviar ubicaciones manualmente.

El adaptador conserva ahora las comprobaciones nativas observadas en un registro del perfil AP. Se verificaron las comprobaciones duplicadas, el aislamiento de sesiones y el arranque con el registro activado.

El siguiente hito es detectar una entrega real de tesoro y validar la carga de partida con pases recibidos. Quedan pendientes las restricciones de acceso, los efectos de historia y la persistencia de los eventos de recogida.

Dandori Desktop puede ayudar a estudiar la organización de mapas y objetos. Cualquier integración de sus herramientas o formatos debe comprobarse con la versión concreta de Pluckomp. No se distribuyen archivos del juego.
