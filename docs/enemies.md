# Configuración de enemigos y plataformas

Toda la información sobre la personalización del comportamiento de enemigos y plataformas móviles.

## Configuración general en atributos del mapa (tiled)

### Enemigo o plataforma

Desde la versión 5.2 ya no hay una sola plataforma configurable.
Lo único que hay que hacer es marcar el objeto configurando el *class* a **platform** para que se convierta en una plataforma móvil. Para los enemigos se dejar vacío.
El sprite seleccionado será el usado para la plataforma pudiendo usarse cualquiera de los sprites.

### Configuraciones generales

* **jumpOnEnemies** permite hacer que tu personaje salte sobre los enemigos sin aplicar daño. Si activas **killJumpingOnTop** se anula esta.

* **enemiesNormalCollide** habilita la colisión de enemigos con el escenario en modo normal (los que se mueven en diagonal)

* **enemiesRespawnInScreen** activa el mecanismo por el cuál los enemigos resurgen después de matarlos. El enemigo se mostrará parpadeando breves momentos antes de aparecer.

* **totalEnemiesPerScreen** permite poner en cada pantalla más enemigos de los que se ven a la vez (**maxEnemiesPerScreen**). Solo se activa si es mayor que **maxEnemiesPerScreen**. En pantalla están los primeros de la lista (según la propiedad **order** de cada enemigo, o en el orden en que se crearon en Tiled) y, al morir uno, entra el siguiente parpadeando en su posición inicial. Con **enemiesRespawnInScreen** la lista vuelve a empezar (sin repetir uno que ya esté en pantalla); sin él, cuando ha salido el último ya no aparecen más. Ojo: un enemigo invencible o una plataforma no mueren y ocupan su hueco para siempre.

* **enemiesRotationRandom** hace que, con **totalEnemiesPerScreen**, al morir un enemigo entre uno al azar de la lista en vez del siguiente. Los primeros en pantalla siguen siendo los primeros de la lista. Con **enemiesRespawnInScreen** puede volver a salir el que acaba de morir; sin él, cada enemigo sale una sola vez.

* **enemiesSlowDown** indica al motor que en lugar de morir los enemigos se ralentizen aumentando su velocidad de nuevo poco a poco hasta llegar al máximo de velocidad, que es 3. Ejemplo: Tienes un enemigo velocidad 1, lo ralentizas... a continuación se para unos instantes y empieza a acelerar hasta que llega a velocidad 3.

* **enemiesSound** activa sonido para aquellos enemigos que tienen una sóla dirección de movimiento, como los *one direction* o los enemigos trampa. El sonido lo harán al final de su trayecto. Por ejemplo, se simula el sonido de una gota o del choque con algo.

* **enemiesCollisionProtaDamage** hace que el contacto con el protagonista también quite vida al enemigo.

* **enemiesTrapShowWhileStatic** hace que los enemigos trampa se vean mientras están quietos (por defecto están ocultos hasta que se disparan).

* **bossInvinciblePeriod** tiempo de invencibilidad del jefe tras recibir un golpe. 0 (por defecto) lo desactiva.

* **enemiesRandomMovements** con esta opción se habilita un modo por el que los enemigos harán movimientos erráticos dentro de su configuración.

### Distancia de enemigos en modo Alerta

* **enemiesAlertDistance** permite indicar la distancia a la que etarán alerta los enemigos en este modo. Los valores son **near**, **medium** y **far**

### Enemigos que disparan

* **enemiesShoot** Habilita la capacidad de disparar a los enemigos. Para habilitar este modo indicaremos en el atributo **enemiesShoot** con el valor **1** o superior, para lo contrario dejarlo en **0**.

**enemiesBulletCollision** permite indicar si las balas enemigas chocarán o no contra tiles no traspasables.

**enemiesShootDirection** indica la dirección a la que dispararán los enemigos. Hay que tener en cuenta que, de momento, no distinguen si te están viendo o no, por lo que te dispararán por delante y por detrás así como arriba y abajo.

**enemiesShootSpeed** cambia la velocidad de la bala de los enemigos entre _slow_ (lenta) y _fast_ (rápida)

**enemiesShootingLookAtPlayer** activa la característica por la cual los enemigos te miran al dispararte aunque no te estén mirando

**enemiesShootOnlyLookingPlayer** obliga a los enemigos a estar mirando al player para disparar

**enemiesShootCooldown** espera de cada enemigo entre disparos (0-255), contada desde que desaparece su bala. 0 (por defecto) significa sin espera.

**bulletsCollisionWithBullets** hará que las balas de los enemigos colisione con las tuyas

![Enemies shoot direction](imgs/enemies_shoot_direction.png)

Las opciones son **horizontal**, **vertical** o **all** (las 2 anteriores)

Para configurar el sprite de bala tenemos el fichero bullet.zxp y bullet_overhead.zxp 

![](imgs/bullet_overhead.png) ![](imgs/bullet_no_animation.png)

### Comportamiento de enemigos perseguidores

* **enemiesPursuitCollide** permite indicar si los enemigos que te persiguen atraviesan o no tiles no traspasables

## Configuración individual de cada enemigo/plataforma

### Posición inicial

Para ello deberás seleccionar la capa objects y arrastrar el 1er sprite del enemigo a posicionar donde quieras que aparezca inicialmente.

Como truco, si pulsas la tecla Ctrl el enemigo se situará respetado la rejilla.

En la propiedad **type** de este objeto deberás introducir el text **enemy**

Es recomendable que le pongas un nombre al mismo para cuando referencies la posición final a este. E.g. enemy_1

### Posición final

* Haz clic en el botón **Insert point**.
* Pon este punto donde quieras que pare el enemigo manteniendo la tecla Ctrl.
* Añade a este punto una **propiedad personalizada** (custom property) **de tipo objeto** y selecciona el enemigo relacionado con este punto.

![](images/enemy_movement.png)

### Tipos de movimiento

El enemigo permite múltiples tipos de movimiento:

* **Horizontal**, el enemigo y su trayecto están a la misma altura.

![](images/enemigos_movimiento_horizontal.png)

* **Vertical**, el enemigo y su trayecto están en la misma vertical.

![](images/enemigos_movimiento_vertical.png)

* **Diagonal**, el enemigo y el punto final no están a la misma altura ni en la misma vertical.

![](images/enemigos_movimiento_diagonal.png)

* **Parado**, el enemigo está quieto sin moverse.

### Modo de comportamiento

Una vez elegido el movimiento se puede elegir el comportamiento. Esto se hace añadiedo al enemigo la propiedad **mode** del tipo **enemyMovement**

![enemy modes variable](imgs/enemy_mode.png)
![enemy modes](imgs/enemy_mode_options.png)

* **Normal**, no altera el tipo de movimiento (por defecto)

* **Alerta**, el enemigo está haciendo su movimiento configurado hasta que te acercas lo suficiente cuando el enemigo perseguirá al protagonista. Volverá a su estado inicial cuando entres de nuevo a la pantalla. Los enemigos no te perseguirán si estás invencible.

* **Persecución** (ignorará el tipo de movimiento), el enemigo perseguirá al protagonista. Los enemigos no te perseguirán si estás invencible.

* **Una dirección** (requiere un tipo de movimiento horizontal o vertical). el enemigo solo se moverá en una dirección y cuando llegue al final saldrá del mismo punto inicial. Hay que tener en cuenta en los sprites si la dirección es abajo o arriba. Para izquierda o derecha usará los habituales.

* **Clockwise** (sentido agujas de reloj), el enemigo se moverá en el sentido de las agujas de un reloj formando un cuadrado, para ello requiere un tipo de movimiento diagonal para que se aprecie.

* **Anticlockwise** (sentido contrario agujas de reloj), el enemigo se moverá en el sentido contrario de las agujas de un reloj formando un cuadrado, para ello requiere un tipo de movimiento diagonal para que se aprecie.

* **Trampa**. Los enemigos de este tipo quedarán ocultos a la vista del player. Una vez tiene enfilado al player (verticalmente, horizontalmente o ambos configurable) aparecerá disparado contra él.

Para los enemigos de tipo trampa existe un parámetro adicional configurable por enemigo. Se trata del **trapContinousMode** del tipo *enemyTrapContinousMode*. Activando este atributo puedes hacer que tu enemigo trampa esté "disparándose" continuamente.

![](images/enemyTrapContinousMode.png)

Las opciones disponibles son:
* **no** por lo que sólo se activará al enfilar (modo normal)
* **horizontal** se dispara de manera horizontal (ambas direcciones) continuamente en la dirección del player
* **vertical** se dispara de manera vertical (ambas direcciones) continuamente en la dirección del player
* **all including diagonals** se dispara continuamente en todas las direcciones (hasta en diagonal) en la dirección del player

_NOTA: todos aquellos modos de comportamiento que se usen en enemigos usarán espacio del motor y lo liberarán si ningún enemigo los usa_ 

### Cantidad de vida

Puedes asignarle la cantidad de vida que tiene cada enemigo, por ejemplo si le pones cantidad de vida 5 el protagonista le tendrá que disparar 5 veces para matarlo.

Para ello solo tienes que añadir una propiedad personalizada **life** **de tipo int** con el valor de la vida. Si no la defines, por defecto, el enemigo tiene una unidad de vida.

![](images/vida_enemigo.png)

### Enemigos invencibles

Para añadir enemigos invencibles solo tendras que ponerle en el atributo **life** el valor **99** o añadir la propiedad **inmortal** a *true*

### Orden

Con la propiedad **order** (de tipo int) eliges el orden de los enemigos dentro de su pantalla, de menor a mayor. Los que no la tienen van detrás, en el orden en que se crearon en Tiled. El orden decide qué enemigos salen primero cuando hay más que **maxEnemiesPerScreen** (los que sobran no se cargan) y, con **totalEnemiesPerScreen**, en qué orden van entrando.

### Espera (cooldown)

Con la propiedad **cooldown** (de tipo int, de 1 a 255) el enemigo espera un tiempo al entrar en la pantalla. Poniendo un valor distinto a cada uno, salen en distinto momento. Usa la misma unidad que **enemiesShootCooldown**. Sin la propiedad, no espera.

* **Una dirección**: aparece en su posición inicial y espera ahí quieto antes de salir, al entrar en la pantalla y en cada pasada. Mientras espera se ve, hace daño y se le puede matar.
* **Resto de modos**: espera oculto (ni hace daño ni se le puede matar) y luego aparece. Solo espera al entrar en la pantalla o, con **totalEnemiesPerScreen**, cuando le toca entrar.

Las plataformas la ignoran. Un enemigo que está esperando cuenta como vivo para completar la pantalla.

### Velocidad

Puedes establecer la velocidad del enemigo, para ello solo tienes que añadir en el mismo una propiedad personalizada **speed** de tipo **enemySpeed** y seleccionar entre 1, 2 o 3 de más lento a más rápido. Si no añades la propiedad se establecerá a 3 como venía funcionando hasta ahora.

1. El enemigo se moverá cada 4 frames.
2. El enemigo se moverá cada 2 frames.
3. El enemigo se moverá cada 1 frame (Opción por defecto).

![](images/enemyspeed.png)

### Color

Con el atributo **color** puedes dar un color a los enemigos. Por defecto es el color marcado en background. Puedes usar cualquier color del Spectrum.

NOTA: Para activar los colores de sprites debes tener activado **graphicsSpriteColors** en la configuración general del mapa.

### Disparo

Para habilitar el disparo individual del enemigo se debe usar el atributo **shoot** de tipo **bool**. Por defecto este atributo esta deshabilitado.

NOTA: Para que el enemigo pueda disparar el atributo **enemiesShoot** debe estar en 1 o superior. Si no lo está no disparará aunque tenga este atributo habilitado.

### Animación del enemigo

Se puede configurar la animación de cada enemigo/plataforma de forma individual de tal manera que use una animación simple(2 sprites) o normal(4 sprites).

Con el atributo **sprites** podemos configurar el número de sprites que queremos usar. Indicando 0 usará sólo 2 sprites (el seleccionado y el de su derecha). No configurándolo o indicando 1 usará 4 sprites (sistema tradicional, el seleccionado y el de su derecha y los 2 de la siguiente fila de sprites).

Ejemplo de 2 sprites:
* Plataformas
* Enemigos que no distinguen direcciones

Ejemplo de 4 sprites:
* Enemigos que distinguen direcciones
* Plataformas que distinguen direcciones

