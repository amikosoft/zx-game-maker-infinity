# ULA Plus en tu juego

Para que tu juego haga uso de las virtudes ULA Plus deberás seguir los pasos enumerados a continuación:

- Verifica que tienes marcada la opción en tu mapa

![Parametro ulaplus](images/ulaplusconfig.png)

- Abre con ZXPaintbrush el fichero tiles.zxp de tu carpeta de assets/map en el proyecto

- Importa una paleta de colores ula+ y guarda el fichero

Con los pasos anteriores ya se generaría el juego usando esa paleta pero no verías en el Tiled los colores del ula+.

A continuación se indica como configurar para verlos sin que afecte al juego:

- Exporta la imagen en formato png con un nombre diferente a *tiles.png*, por ejemplo *tiles_ulaplus.png*, dentro de tu carpeta de assets/map en el proyecto

- Abre en tu editor de textos favorito el fichero map.tmlx y busca "tiles.png" dentro de él para sustituirlo e indicar el nuevo "tiles_ulaplus.png"

![Nombre fichero ulaplus en map.tmx](images/ulaimagemap.png)

Una vez que guardes ya lo verás con tu configuración ula+ sin afectar a tu proyecto

