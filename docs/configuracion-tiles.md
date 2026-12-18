# Configuración de tiles

## Distribución de TILES

Aquí está la distribución de tiles para entender cómo están distribuidos.

![](imgs/tiles-general.png)

Los tipos de tile también se pueden asignar sin Tiled, desde el popup **CONFIGURAR TILES…** del editor de mapa (ver [Interfaz visual](visual-interface.md)).



## Tiles que aparecen al completar la pantalla

Los tiles de tipo **appear** (o un rango, de **appear** a **appear_end**) funcionan al revés que los bloques de enemigos (**unlockable**): no se ven hasta que la pantalla queda completada. Se comportan según la zona del tileset en la que estén:

* **Sólidos** (antes del tile **unlockable**): un muro o un puente que aparece.
* **Traspasables o plataformas** (después de **unlockable**): una plataforma que aparece en vista lateral.
* **Decorado**: flechas o señales que guían al jugador, sin colisión.

La pantalla se completa igual que con los bloques de enemigos: matando a todos los enemigos o al jefe, cogiendo el item (**shouldPickUpItems**), rompiendo los tiles rompibles (**breakableCompletesScreen**), acertando el código o resolviendo el puzle de salidas. Al completarla se redibuja la pantalla entera.

Consideraciones:

* Tienen que ir antes del tile **flag** (los items no pueden aparecer) y no pueden ser animados.
* Si son sólidos, no los pongas donde pueda estar el jugador al completar la pantalla, o se quedará dentro.
* Solo ocupan memoria si están en el mapa.
