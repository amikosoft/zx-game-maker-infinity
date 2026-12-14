# Layout del juego

A partir de v4 de ZX Infinity se puede configurar el layout del juego. Además el layout inicial ha cambiado.

![Layout](imgs/screencapture.png)

## Tamaño del layout

Desde los atributos generales del juego puedes configurar el tamaño del layout usando los siguientes parámetros:

* **Output chunk width** que permite configurar el ancho del layout en chunks (máximo 32, por defecto 30)
* **Output chunk height** que permite configurar el alto del layout en chunks (máximo 24, por defecto 19)

![Layout size](imgs/layoutSize.png)

*NOTA*: Recuerda que tienes que adaptar el tamaño de las pantallas a estos nuevos valores.

## Encuadre del layout

Con el encuadre del layout se puede configurar el tamaño del encuadre que se mostrará alrededor del layout.
El encuadre del layout se puede configurar usando los siguientes parámetros:

* **layoutSkipWidth** que permite configurar cuántos espacios desplazar a la derecha el layout (esto junto con Output chunk width no pueden superar los 32 espacios)
* **layoutSkipHeight** que permite configurar cuántos espacios desplazar arriba el layout (esto junto con Output chunk height no pueden superar los 24 espacios)

![Layout skip](imgs/layoutSkip.png)

Hay que tener en cuenta que el HUD del juego se deberá modificar para adaptarlo al nuevo layout.

## Posibilidades

Con este sistema de layout se pueden crear combinaciones que hagan que tu juego se diferencie de los demás.
Por ejemplo:

* puedes hacer que el ancho sea más pequeño y el alto que ocupe toda la pantalla dejando el hud a la derecha.

* puedes dejar una fila arriba para el hud y el resto para el layout.

Tu imaginación es el límite.