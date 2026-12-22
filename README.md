# ZX Infini7y

Herramienta para crear juegos para ZX Spectrum 128K y ZX Spectrum Next de manera visual, usando [Tiled](https://www.mapeditor.org/) para los mapas y el editor de imágenes que prefieras.

Recomendamos [ZX Paintbrush](https://sourcesolutions.itch.io/zx-paintbrush), pero puedes usar el editor que quieras siempre que las imágenes cumplan las restricciones de la máquina (color, tamaño).

## Tecnología

ZX Infini7y usa [Boriel's ZX Basic](https://zxbasic.readthedocs.io/en/latest/), la librería de sprites [GuSprites](https://github.com/gusmanb/GuSprites) y Python para el lanzador y los scripts de compilación.

## Instalación

Descarga la última versión para tu sistema desde las [releases de GitHub](https://github.com/amikosoft/zx-game-maker-infinity/releases):

- Linux: `ZXInfini7y-linux.tar.gz`
- Windows: `ZXInfini7y-windows.zip`
- macOS: `ZXInfini7y-macos.tar.gz` (sin Jugar Normal / RF ni ejecutables del juego: Spectral no existe para macOS)

Descomprímela y abre `ZXInfini7y` (`ZXInfini7y.exe` en Windows). No necesitas instalar Python: todo lo que usa el motor va incluido.

Junto a él verás también `zxinfinity` (`zxinfinity.exe` en Windows): no lo abras, es la herramienta de consola que el lanzador usa por dentro para compilar. Si lo abres, también arranca el lanzador, pero con una ventana de consola detrás.

En macOS la aplicación no está firmada y Gatekeeper la bloquea la primera vez que la abres. Para permitirla, haz clic derecho sobre `ZXInfini7y` → **Abrir** y confirma, o quita la cuarentena desde el Terminal, en la carpeta donde la descomprimiste:

```
xattr -dr com.apple.quarantine ZXInfini7y
```

Además, instala por tu cuenta:

- [Tiled](https://www.mapeditor.org/), para los mapas (el motor lo usa para exportarlos al compilar).
- El compilador [Boriel ZX Basic](https://zxbasic.readthedocs.io/en/latest/), versión 1.19 o superior: no viene con el motor. Si no lo encuentra, el lanzador te avisa y puede **descargarlo e instalarlo** por ti en `boriel_dist/<sistema>`. También puedes hacerlo a mano: descarga la distribución de tu sistema desde las [descargas de Boriel](https://zxbasic.readthedocs.io/en/latest/archive/) y descomprímela en `boriel_dist/<sistema>` (`linux`, `windows` o `macos`), de forma que quede `boriel_dist/<sistema>/zxbc`. En macOS Boriel necesita Python 3.10 o superior instalado.

El código BASIC del juego (`src/targets/`) se puede editar: se compila con Boriel cada vez que compilas tu juego.

Si quieres modificar el motor, consulta [CONTRIBUTING.md](CONTRIBUTING.md).

Puedes encontrar más fuentes para tus juegos en [ZX Origins](https://damieng.com/typography/zx-origins/).

## Cómo empezar

Desde el lanzador, en **Soporte → Info Rápida**, tienes un resumen de los menús y las herramientas. La documentación completa está en la web:

- Web y documentación: [https://zxinfinitydocs.great-site.net/](https://zxinfinitydocs.great-site.net/)
- GitHub: [https://github.com/amikosoft/zx-game-maker-infinity](https://github.com/amikosoft/zx-game-maker-infinity)
- Telegram: [https://t.me/+R5PUBeHV0WhlMjQ0](https://t.me/+R5PUBeHV0WhlMjQ0)
- Discord: [https://discord.com/channels/942735294359277578/1390332022630907945](https://discord.com/channels/942735294359277578/1390332022630907945)

Si quieres apoyar el proyecto, puedes hacer una [donación](https://www.paypal.com/donate/?hosted_button_id=TF4WN7542U5KE).

## Créditos

* Amikosoft (Autor)
* [Einar Saukas](https://github.com/einar-saukas) ZX0
* [Emmanuel Marty](https://github.com/emmanuel-marty) Salvador
* [PixelArtM](https://twitter.com/PixelArtM) Sprites
* [Jimmy Devesa](https://twitter.com/Jimmy_Devesa) Música In Game
* [Beyker](https://twitter.com/Jimmy_Devesa) Música menú
* [Isaías](https://isaiasdiaz.itch.io/) make-game.bat
* [shiru8bit](http://shiru.untergrund.net) Beeper FX Sounds
* [Juan Antonio](https://x.com/JuanAntonio1072) bin2tap example, loader.bin e Improved Beeper player
* [r-lyeh](https://github.com/r-lyeh) Spectral emulator
* [Damien Guard](https://damieng.com/) Fuentes ZX Origins

## Agradecimientos

* [Jose Rodriguez](https://github.com/boriel)
* [Agustín Gimenez Bernad](https://github.com/gusmanb)
* [Tiled](https://www.mapeditor.org/), especialmente a **eishiya**
* [Duefectu](https://twitter.com/Duefectu)
* [cmgonzalez](https://github.com/cmgonzalez)
* [Augusto Ruiz](https://github.com/AugustoRuiz)
* [@briefer_666](https://briefer.itch.io/)
* [cronomantic](https://github.com/cronomantic)
* [Juan Antonio](https://x.com/JuanAntonio1072)
* [Conrado Badenas](https://conradobadenas.wordpress.com/)
* [programadorhedonista](https://github.com/programadorhedonista)

Y a todo el grupo de ZX Basic de Boriel de Telegram

## Licencia

ZX Infini7y se distribuye bajo la licencia [GNU AFFERO GENERAL PUBLIC LICENSE](LICENSE). Puedes hacer los juegos que quieras con él.

**Si modificas el código del motor, debes publicar tu versión de acuerdo con la licencia GNU AFFERO GENERAL PUBLIC LICENSE.**

Si usas assets del motor, cosa que desaconsejamos por aquello de la originalidad, menciona en los créditos, según lo que uses:

* Gráficos: al motor y a [PixelArtM](https://twitter.com/PixelArtM)
* Efectos de sonido: a [shiru8bit](http://shiru.untergrund.net)
