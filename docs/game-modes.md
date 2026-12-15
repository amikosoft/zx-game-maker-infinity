# Configuración de tipos de juego

Toda la información sobre la personalización del comportamiento del juego

## Configuración general en atributos del mapa (tiled)

### Modo de visualización

La vista del juego se puede configurar de 2 maneras usando **gameView**

* **side** hará que tu juego sea un plataformas 2d con vista lateral
* **overhead** indica al motor que use vista "cenital" para tu juego (tipo zelda)

Entre ambos juegos hay diferencias como el salto o el tipo de movimiento del personaje protagonista. El objetivo en ambos será el mismo.

### Configuración del player

El player debe estar posicionado en el mapa para indicar su posición inicial.

![Player initial position](imgs/player_start.png)

El player viene configurado por defecto (con el class **player**) y se pueden cambiar algunos de sus atributos desde aquí (sustituyendo a los indicados en los atributos globales).

![Player attributes](imgs/player_properties.png)

Los siguientes atributos son:

* **color**: color del sprite
* **energy**: energía del personaje
* **lives**: vidas

### Modo de juego

Además de cómo visualizar el juego se puede indicar la dinámica del mismo con **gameMode**:

* **normal**: mapa libre (por defecto).
* **arcade**: hay que limpiar cada pantalla (matar enemigos / coger objetos) para pasar a la siguiente.
* **levels**: el juego se organiza por niveles (cada fila del mapa es un nivel) y al abrir la puerta del nivel se pasa al siguiente.
* **vertical levels**: como *levels*, pero cada columna del mapa es un nivel; arriba y abajo se cambia de pantalla y por los lados se vuelve por el lado contrario. El personaje empieza arriba o abajo de la primera columna y cada nivel empieza en la misma fila.

Los proyectos antiguos sin **gameMode** siguen funcionando con **arcadeMode** y **levelsMode**, que se explican a continuación.

**arcadeMode** permite activar dicho modo para nuestro juego. La dinámica del juego será un pelín distinta:

* En este modo hay que "pasarse" cada pantalla para pasar a la siguiente, no se puede ir a la pantalla siguiente y volver a la anterior. Son independientes
* Para diseñar las pantallas en Tiled lo haremos una detras de otra en una sóla línea.
* Para superar una pantalla habrá que recoger todos los items y al hacerlo aparacerá la llave para pasar a la siguiente pantalla
* Se pueden añadir tantos items como se quiera en la pantalla.
* Tendremos que definir en cada pantalla donde aparece el personaje (mainCharacter)
* No es necesario definir suelo y paredes en la pantalla para limitar la misma, si el personaje atraviesa los límites, aparecerá en el lado opuesto.

![](images/arcade_mode.png)

**explorationModeEnabled** añade al menú una opción para elegir entre modo arcade y modo exploración. En modo exploración los enemigos no se mueven (las plataformas móviles sí), de forma que el jugador puede recorrer el mapa tranquilamente.

**explorationModeStart** indica qué modo aparece seleccionado al empezar en ese menú: *arcade* (por defecto) o *exploration*.

**levelsMode** indica al motor que debe comportarse como un juego por niveles. La dinámica del juego será la siguiente:

* En este modo hay que "pasarse" cada pantalla para pasar a la siguiente, no se puede ir a la pantalla siguiente y volver a la anterior. Son independientes
* Para diseñar las pantallas en Tiled lo haremos como en el modo normal sólo que cada fila de pantallas será un nivel.
* Para superar un nivel deberás coger una llave y abrir una puerta. El sitio donde esté da igual.
* El inicio del personaje (mainCharacter) se deberá hacer únicamente en la primera pantalla y será el mismo para todas por lo que hay que tener un hueco reservado para el inicio en todos los niveles
* En este modo si el personaje cae por abajo del nivel recibirá daño y rebotará.
* Por arriba no se podrá salir el personaje
* Por último, hay que tener en cuenta que tanto la primera pantalla como la última de cada nivel tienen que tener muros para que no se salga el personaje o fallará el juego (ya puedes hacer tu ghost'n'goblins)

### Fin de la partida: victoria u oscuridad

Por defecto el juego se gana al conseguir todos los items (**goalItems**) o al matar al jefe final (pantalla con **finalScreen**). Con **allItemsMode** y **finalBossMode** se elige qué pasa en cada caso:

* **victory** (por defecto): se gana la partida. Con ítem final (**finalItemTile**), conseguir todos los items lo hace aparecer, como siempre.
* **darkness**: no se gana. Todas las pantallas pasan a ser oscuras hasta acabar la partida: se usan los tiles de **tiles_dark.zxp**, la linterna sigue dando luz y los interruptores ya no aclaran. Se vuelve a la normalidad al empezar una partida nueva.

Con *darkness* hay que ganar de otra forma. Por ejemplo, conseguir todos los items apaga el mapa y luego hay que matar al jefe final (con **finalBossMode** en *victory*) o coger el ítem final, que sigue apareciendo. Si no queda ninguna forma de ganar, la compilación avisa con un *warning*.

**finalBossMode** no tiene efecto en modo levels, y **allItemsMode** tampoco en arcade, en levels ni con **goalItemsMode** en *disabled*.

### Nivel completado y reinicio (modos arcade y levels)

* **levelRestartOnDeath**: al perder una vida se reinicia el nivel entero (en arcade, la pantalla; en levels, todas las pantallas del nivel): objetos, enemigos y bloques rotos vuelven a su estado inicial y el personaje a su inicio. En estos modos no hay banderas (checkpoints).
* **levelCompleteWait**: cuándo se continúa al completar el nivel: *time* (pasados **levelCompleteFrames**, por defecto), *enter* (al pulsar ENTER) o *fire* (al pulsar disparo). Con *enter* o *fire* se indica la tecla bajo el mensaje.
* **levelCompleteFrames**: con *time*, frames que se muestra el mensaje o la pantalla de nivel completado (50 = 1 segundo). Por defecto, 100. Con 0 no hay mensaje.
* **levelCompleteBig**: el mensaje de nivel completado se muestra a doble tamaño (16x16 por letra, máximo 16 caracteres).
* **levelCompleteClear**: se limpia la zona de juego antes de mostrar el mensaje.
* **levelCompleteMulticolor**: cada letra del mensaje se pinta con una tinta distinta, del 1 al 7.
* **levelCompleteColor**: color al que cambian los tiles de la pantalla al completar el nivel (como **livesDeadBackgroundColor** al morir). 0 = sin cambio.
* **levelCompleteMusic**: suena la música 3 (*music3*) mientras se muestra el mensaje; después vuelve la del juego. Requiere música y *music3.tap*.
