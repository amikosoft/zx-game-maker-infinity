# Mapa del juego

A partir de v4 de ZX Infinity se puede ver el mapa del juego in-game.

## Funcionamiento

El mapa de juego se activará en el menú de *pausa* con el mismo botón. Cada pantalla se pintará representada por un cuadrado con distintos colores según su estado. Los estados/colores son los siguientes:

* **Rojo** no visitada
* **Azul** visitada
* **Verde** completada (si tuviera algún objetivo)

La pantalla donde te encuentres en ese momento se pintará con una **X**.

El pintado de mapa representa las pantallas según lo configurado en Tiled quedando de la siguiente manera (cada X es una pantalla):

```
X-X-X-X-X
X-X-X-X-X
X-X-X-X-X
X-X-X-X-X
```

Empieza a dibujarse desde la parte superior izquierda de la pantalla pudiendo ajustarse según la parametrización.

## Configuración

Hay 2 maneras de activar el mapa in-game:

* Meter el fichero **gamemap.scr** en la carpeta **assets** de tu proyecto dentro de *screens*.

![Layout](imgs/screenmap.png)

* Activar la opción **gameMapRooms** en los atributos generales del juego. También se puede combinar con la opción anterior.

![Layout](imgs/forcedmap.png)

## Parametrización

Una vez activado el mapa del juego se debe parametrizar el mapa del juego. Para ello se debe configurar en los atributos generales del juego lo siguiente:

* **gameMapXAdjustment** permite desplazar el mapa del juego horizontalmente para ajustarlo a tus necesidades.
* **gameMapYAdjustment** permite desplazar el mapa del juego verticalmente para ajustarlo a tus necesidades.
* **gameMapOnlyVisited** si está activo, sólo se mostrarán las pantallas visitadas en el mapa del juego.
* **gameMapSeparatedRooms** indica al motor que muestre las habitaciones del mapa juntas o separadas.
* **gameMapCurrentChar** carácter que marca la habitación actual (uno, sin comillas ni barra \\). Por defecto, *X*.
* **gameMapCurrentShowChar** muestra ese carácter en la habitación actual; desactivado, sólo se ve su color y parpadeo.
* **gameMapColorVisited** color de las pantallas visitadas: tinta, papel, brillo y parpadeo. La habitación actual se pinta con el color de su estado.
* **gameMapColorNotVisited** color de las pantallas no visitadas: papel y brillo (sin parpadeo). La tinta (7 = blanco) se usa sólo en la habitación actual.
* **gameMapColorCompleted** color de las pantallas completadas: papel y brillo (sin parpadeo). La tinta (7 = blanco) se usa sólo en la habitación actual.

