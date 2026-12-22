# Configuración de opciones de pantalla

Cada pantalla tiene sus atributos que puedes configurar para darle un comportamiento especial.

Para ello debes añadirle un punto (point), o no, del tipo/class **screen_attributes** y configurarle al menos un atributo de los aquí indicados:

![Screen properties](imgs/screen_properties.png)

## Color de fondo

El atributo **background** te permite indicar al motor que la pantalla use este color como fondo, en lugar del establecido en los atributos generales de tu juego. Con esto se soluciona un problema de v2 con *dropTile* que sólo funcionaba cuando no tenías un tile establecido en esa parte. Además te ahorras tener que poner un tile de color dentro de tu colección para los distintos entornos que tengas.
Por ejemplo, esto se puede usar para establecer un fondo Azul si estás al aire libre y un fondo oscuro con la tinta roja si estás en una caverna.
También puedes simular entornos más oscuros conforme vas profundizando en una caverna.
Se puede combinar con el atributo *tile*.

## Tile de fondo

El atributo **tile** hace la misma función que background sólo que altera el tile de fondo (el tile 0 vacío) por el aquí indicado.
Por ejemplo, si tu juego tiene distintos entornos, entre ellos edificios, puedes usar un tile de pared con distintos colores para cada edificio. ¡¡¡Tienes un tile con distintos colores sin usar espacio en tus tiles!!!
Se debe combinar con el atributo *background*.

## Dark mode

El atributo **dark** te permite indicar al motor que la pantalla esté oscura al entrar en ella. Junto con los nuevos tiles de interruptor podrás hacer que esto cambie durante tu estancia en la pantalla

Con **allItemsMode** o **finalBossMode** en *darkness* todo el mapa puede pasar a estar oscuro durante la partida (ver [Fin de la partida](game-modes.md#fin-de-la-partida-victoria-u-oscuridad)). No hace falta que haya pantallas **dark**.

Con el atributo general **lanternHalo** las pantallas oscuras no usan **tiles_dark.zxp** (en 128K no ocupa memoria): quedan negras y, al llevar la linterna, solo se ve un halo alrededor del protagonista, con los tiles de un solo color (**lanternHaloColor**), que en 128K puede parpadear (**lanternHaloFlicker**). En Next, con la linterna, fuera del halo los tiles y los sprites se ven oscurecidos con una trama en lugar de negros.

Cabe recordar que el juego de tiles oscuros se encuentra en el fichero **tiles_dark.zxp**. La lógica de sólidos, etc etc se mantiene igual. Por lo que si tienes un tile sólido en tiles.zxp, tendrás que tener el mismo tile sólido en tiles_dark.zxp pero no tiene por qué pintarse igual. Por otro lado, aunque se llame dark puedes simplemente poner otros colores y ocultar algunos tiles para simular otras cosas. Por ejemplo, puedes usarlo para simular que el jugador entra en una habitación con una luz de neón.

## Segundo juego de tiles

El atributo **tilesAlternative** hace que la pantalla use el juego de tiles de **tiles_dark.zxp** (en Next, *darktiles.png*) aunque no esté oscura, como un segundo juego de tiles. Los números de tile mantienen su función (sólidos, puertas, items...): sólo cambia el dibujo y, en 128K, sus colores. Tiled muestra siempre *tiles.png*, así que estas pantallas se verán distintas en el juego.

Con **lanternHalo** una pantalla puede tener a la vez **tilesAlternative** y **dark**: el halo deja ver el segundo juego de tiles. Sin **lanternHalo** las pantallas oscuras ya usan ese juego. Con alguna pantalla con este atributo, **tiles_dark.zxp** se empaqueta aunque se use **lanternHalo**.

## HUD Alternativo

El atributo **hud2** te permite indicar al motor que la pantalla use un HUD alternativo en esa pantalla. El scr asociado que debe existir es *hud2.scr*. Por defecto se usa el HUD normal de siempre.

## Pantalla en modo cenital (side mode)

Para los juegos en vista lateral ahora se puede indicar que una pantalla funcione en modo cenital. Para ello se debe usar el atributo **cenital** (modo cenital). 

En estas pantallas no se puede saltar y los tiles de escalera no tienen efecto. Hay que tener en cuenta de no introducir plataformas en este modo pues no cambian su comportamiento y puede quedar raro

## Energía de jefe (boss)

Indicando el atributo **bossEnergy** harás que esta pantalla funcione con una barra de energía única para todos los enemigos de la pantalla. Cualquier enemigo que pueda recibir daño lo bajará del total de la barra. Una vez se consuma la barra desaparecerán todos los enemigos que no volverán a aparecer.

## Última pantalla

El atributo **finalScreen** marcado con **true**, junto con el atributo **bossEnergy** distinto de 0, indicará al motor que esta pantalla es la pantalla de jefe final. Es decir, cuando desaparezcan todos los enemigos de la pantalla, el juego terminará. Con el atributo general **finalBossMode** a *darkness*, en vez de terminar el juego todas las pantallas pasan a ser oscuras (ver [Fin de la partida](game-modes.md#fin-de-la-partida-victoria-u-oscuridad)).

## Música in-game por pantallas

El atributo **music** permite definir qué música cargar al entrar en esa pantalla

Antes de continuar, revisa cómo añadir las canciones al juego en [Música](musics.md).

### Músicas disponibles

Aquí podrás configurar 1 cambio de música por pantalla, no haciendo el cambio si ya se está reproduciendo la misma canción.

Por otro lado, se reproducirán las canciones tantas veces como cambien, permitiendo asignar canciones por ambientes y no por progreso.

*Por ejemplo*: entras a una cueva y suena la canción de la cueva, en cuanto sales vuelves a la canción de la aventura principal.

Por último pero no menos importante, en infinity puedes indicar que te ponga cualquiera de las canciones que tienes en tu juego (repetir es ahorrar).

Tienes disponibles las siguientes opciones: 

* **music** o **music1** tema principal de la aventura

* **music2** tema auxiliar 1 

* **music3** tema auxiliar 2

* **title** canción del título del juego (que puede servir para el juego también)

* **ending** canción para cuando ganas

* **gameover** tema para cuando pierdes o para cuando no te gusta la pantalla

* **no_music** desactiva la música en el juego hasta que se llegue a una pantalla con música


## Pantalla de destino para teleport

El atributo **teleportTo** te permite indicar a qué pantalla se teletransportará el jugador cuando entre en un portal.

*NOTA: Para que funcione tienes que habilitar la opción **teleportEnabled** en las opciones genéricas*

Las pantallas se identifican por su número de pantalla (empezando por 1) de izquierda a derecha y de arriba a abajo en Tiled. Por ejemplo, si tienes un mapa de 5x5, la pantalla 1 es la primera de la izquierda/arriba y la pantalla 25 es la última de la derecha/abajo.

### Activación

Cuando el jugador entra en un tile **teleport** y pulsa *disparo*, se teletransportará a la pantalla indicada en el atributo **teleportTo**.

El tile **teleport** es el siguiente:

![Tile Teleport](imgs/tileTeleport.png)

Hay que tener en cuenta que la validación se hace desde el centro del player por lo que se recomienda poner como mínimo un conjunto de 2x2 tiles para que se detecte bien.

### Funcionamiento

Para que funcione el teleport se deben poner los tiles **teleport** en Tiled. Además se debe configurar el atributo **teleportTo** en la pantalla afectada. Dependiendo de lo configurado en las pantallas afectadas, el teleport será de un tipo u otro.

SOLO SE PUEDE PONER UN PORTAL POR PANTALLA.

Los teleport pueden ser de varios tipos: 

* **Bidreccional** El jugador puede entrar por cualquier lado y saldrá por el lado opuesto. Cada pantalla contiene tiles de teleport y se debe configurar el atributo **teleportTo** en ambas pantallas apuntando la una a la otra.

* **Unidireccional** El jugador puede entrar por un lado y saldrá por el lado opuesto. Sólo una pantalla apunta a la otra.

Ahora pueden pasar 2 cosas según configures:

* Si pones tiles de teleport en la pantalla de destino el jugador empezará ahí la nueva pantalla PERO los tiles no se verán. De hecho, NUNCA se verán los tiles de teleport en una pantalla si no tiene **teleportTo** configurado.

* Si NO pones tiles de teleport en la pantalla de destino el jugador aparecerá en la pantalla de destino PERO en la misma posición que estaba en la pantalla de origen. Por lo que si no pones tiles de teleport en la pantalla de destino ten cuidado de no tapar la entrada con tiles de pared o similares.

* **Unidireccional múltiple** El jugador entraría por la pantalla 1 y saldría por la pantalla 2, pero al entrar por la pantalla 2 saldría por la pantalla 3. Y así sucesivamente.
Para esta configuración simplemente se debe poner el **teleportTo** de cada portal a la siguiente, no estás obligado a poner siempre la misma dirección de entrada y salida.

## Puzle de salidas

Con los atributos **puzzle** y **puzzleExit** la pantalla se convierte en un laberinto: solo se sale por el lado bueno con la combinación correcta de salidas. Solo funciona en el modo de juego normal (ni arcade ni levels).

Cada lado tiene un valor, como en el teclado numérico:

* **8** arriba
* **2** abajo
* **4** izquierda
* **6** derecha

* **puzzle**: la suma que hay que conseguir (un número par entre 2 y 240, y no menor que **puzzleExit**, porque la última salida siempre suma su valor).
* **puzzleExit**: el lado por el que se sale al conseguirla (2, 4, 6 u 8).

### Funcionamiento

* Al entrar en la pantalla la suma empieza en 0.
* Cada vez que el jugador intenta salir por un lado, se suma el valor de ese lado:
    * Si es el lado **puzzleExit** y la suma es exactamente **puzzle**, pasa a la siguiente pantalla y el puzle queda resuelto para el resto de la partida.
    * Si la suma se ha pasado de **puzzle**, salga por el lado que salga, vuelve a 0 y, con los mensajes del HUD activos, se muestra el mensaje **TEXT_PUZZLE** ("PERDIDO" por defecto; se desactiva con **hudShowPuzzleMessage**).
    * En cualquier otro caso (incluido cualquier otro lado) reaparece por el lado opuesto de la misma pantalla.
* Mientras la suma esté a 0, el jugador puede volver por el lado por el que entró sin que cuente. Es la única forma de salir sin resolver el puzle.
* Una vez resuelto, todos los lados quedan libres.

*Por ejemplo*: con **puzzle** 14 y **puzzleExit** 6, el jugador entra por la izquierda, sale por arriba (8) y reaparece abajo, y luego sale por la derecha (8 + 6 = 14): pasa a la pantalla de la derecha.

Consideraciones:

* La pantalla resuelta usa el mismo estado que matar a todos los enemigos o acertar la contraseña: no lo combines con ellos en la misma pantalla.
* En vista lateral, caer por abajo también cuenta (2) y se reaparece arriba.
* Ocupa 2 bytes por pantalla en el banco de datos, en todas las pantallas aunque solo una tenga puzle.
