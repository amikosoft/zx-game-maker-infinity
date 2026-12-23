# ZX Infini7y

Motor para crear juegos de ZX Spectrum 128K y ZX Spectrum Next sin programar: el mapa se dibuja en Tiled, los gráficos con tu editor favorito y todo lo demás se configura desde el lanzador.

![logo](imgs/infinity_logo.png)

## Características

### Plataformas y compilación

* Juegos para **ZX Spectrum 128K** (`.tap`, `.z80`) y **ZX Spectrum Next** (`.nex`, a todo color). Ver [Motor ZX Spectrum Next](next.md)
* Ejecutables del juego para Windows y Linux con el emulador Spectral incluido, y un binario experimental para Linux. Ver [Ejecutables](binarios.md)
* Compilación con Boriel ZX Basic: si falta o es antiguo, el lanzador avisa y lo descarga e instala, o lleva a la página de descargas
* El lanzador se descarga listo para usar, sin instalar Python
* Optimización de código y memoria: más velocidad de juego y más espacio para tu juego
* Gráficas de ocupación de memoria por banco y mapa de memoria (`map.txt`) de cada compilación

### Lanzador y herramientas

* Interfaz visual para todo el motor, con tema claro u oscuro y tamaño de letra configurable
* Varios proyectos, con plantilla por motor, clonado (también a otro motor), versiones cerradas en zip y parámetros guardados de cada compilación. Ver [Gestión de proyectos](proyectos.md)
* Editor de atributos del juego por categorías, con selector de colores del Spectrum
* Editor de textos del juego en cada idioma, con mayor personalización de los textos prefijados
* Opciones del modo consola (joystick) editables
* Gestor de gráficos (tiles y sprites), de sonidos (efectos y músicas) y de pantallas
* Editor de fuentes y fuentes propias para los textos del juego
* Editores visuales del HUD, la pantalla de título, la de redefinir teclas y la del mapa
* Editor de salto (salto personalizado) y editor de mapa (beta), con exportación del mapa completo a imagen
* Herramientas externas configurables: Tiled, editores de gráficos, sonido y música, y emuladores
* Aviso de cambios sin compilar
* Documentación integrada (esta)

### Modos de juego

* Vista lateral (plataformas) o cenital
* Modos **normal**, **arcade** (limpiar cada pantalla), **levels** (cada fila del mapa es un nivel) y **vertical levels** (cada columna es un nivel). Ver [Modo de juego](game-modes.md)
* Modo exploración opcional, elegible en el menú: los enemigos no se mueven
* Al completar un nivel: mensaje configurable (tamaño, colores, música, espera por tiempo o tecla) y reinicio del nivel al morir
* Modo de vidas, con energía por vida y check points configurables. Ver [Modo de vidas](lives-mode.md)
* Nuevo modo consola para joystick (The Spectrum)
* Contraseña al empezar, puntuación máxima y modo demostración
* Botón de pausa y botón de salir del juego

### Protagonista

* El protagonista se configura con su sprite y sus propios atributos
* Sprite distinto al saltar y al caer, animación de disparo y animación de espera (idle)
* Segundo protagonista: aspecto alternativo con el tile changer, o escudo con su propia barra de energía
* Color propio para el protagonista
* Movimiento permanente del personaje (libre, se para al chocar o rebota)
* Item de invencibilidad temporal

### Salto y movimiento

* Tipos de salto predefinidos y salto personalizado con el editor de salto
* Doble salto, salto desde las paredes, cancelar el salto y gravedad baja
* Salto continuo sin pulsar salto
* Planeo (como en Bomb Jack), horizontal o con contador, también con el item planeador
* JetPack con combustible
* Escaleras diagonales (rampas) con número de tiles configurable
* Saltar sobre los enemigos para matarlos o sin matarlos

### Disparo y armas

* Disparo en 8 direcciones (o sólo horizontal en vista lateral)
* Armas: bala, boomerang, espada, mirilla, o bala/boomerang que pasa a espada sin munición
* Item de arma: hay que cogerlo (o comprarlo) para poder disparar
* Munición, distancia del disparo, balas animadas y colisiones configurables (con el escenario y con las balas enemigas)

### Enemigos

* Más movimientos disponibles y configurables, movimientos aleatorios y enemigos en alerta según la distancia
* Enemigos y plataformas comparten configuración; 2 ó 4 sprites por enemigo y color propio para cada uno
* Enemigos que disparan, con múltiples configuraciones (dirección, velocidad, cadencia, sólo cuando te miran...), activables por pantalla
* Enemigos que reaparecen, que se ralentizan en lugar de morir, que chocan con el escenario y enemigos trampa
* Los enemigos pueden soltar objetos al morir
* Pantallas de jefe y jefe final, con invencibilidad tras cada golpe
* Muros de enemigos que se quitan matándolos, cogiendo items o rompiendo tiles
* Sonido para los enemigos

### Objetos, llaves y monedas

* Objetivo de items manual, automático (todos los del mapa) o desactivado, con marcador hacia atrás
* Item final del juego, visible siempre, oculto o visible hasta el final
* Items que se muestran u ocultan según la pantalla esté a oscuras o no; items multicolor (128K)
* Reaparición configurable de cada tipo de item al volver a la pantalla
* Monedas: comprar vidas, munición, llaves, escudo, arma o planeador
* Tiles rompibles, de uno en uno o todos a la vez, que pueden completar la pantalla

### Tiles especiales

* Trampolines, cintas automáticas (con velocidad configurable) y tile pegamento (con varios modos)
* Plataformas manejables por el jugador
* Portales y puertas, con animación y sonido configurables
* Tile teclado: un código que abre puertas o quita los bloques de enemigos
* Tiles traspasables configurables, tiles animados (también ocultables, alternando pares e impares) y tiles que se desvanecen
* Tiles por delante de los sprites

### Pantallas, mapa y HUD

* Hasta 512 tiles: 255 de color y 255 para el modo oscuro
* Pantallas oscuras al entrar e interruptor que cambia entre oscuro y normal
* Al conseguir todos los items o matar al jefe final: victoria o todo el mapa a oscuras (*darkness*)
* Propiedades por pantalla: música, oscuridad, jefe, portales... Ver [Propiedades de pantalla](screen-attributes.md)
* Juego de sprites alternativo por pantalla o en la oscuridad
* Modos de dibujo de sprites (normal, máscara, xor) y selección de modo gráfico
* ULA Plus en 128K. Ver [ULA Plus](ulaplus.md)
* Layout de juego configurable. Ver [Layout de juego](layout.md)
* Pantallas en varios idiomas y en modo consola, y pantalla para redefinir teclas
* Mapa del juego in-game, activable siempre, sólo con las pantallas visitadas y con colores y marcador configurables. Ver [Mapa del juego](mapa.md)
* HUD configurable: barras de energía, título de pantalla y mensajes (con su alineación)
* En Next: pantallas a todo color, tiles con parpadeo y cambio de pantalla con scroll

### Textos y aventura gráfica

* Modo aventura gráfica: textos interactivos en items con progresión de la aventura. Ver [Aventura gráfica](adventure.md)
* Textos del juego en varios idiomas, sin ocupar memoria principal y con tu propio estilo
* Sonido para los textos de la aventura

### Sonido y música

* Música AY por pantallas, reutilizable tantas veces como quieras, y pantallas sin música. Ver [Música](musics.md)
* Botón para activar o desactivar la música
* Efectos de sonido con el beeper, con el reproductor nuevo. Ver [Sonido FX](sound_fx.md)
* Sonido de pasos y de salto con tono configurable, también con música

Todos los atributos del juego, con sus valores, están en la [Referencia de atributos](referencia-atributos.md).
