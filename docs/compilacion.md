# Compilación y ficheros del juego

Al compilar (**Jugar y compilar → Compilar Juego**), ZX Infini7y genera el juego en la carpeta `dist/` del proyecto. Al terminar, el log muestra la carpeta y la lista de ficheros generados en esa compilación.

## ZX Spectrum 128K

| Fichero | Qué es |
|---|---|
| `<juego>.tap` | La cinta del juego, para emuladores y para cargar en un Spectrum real. |
| `<juego>.z80` | Instantánea del juego ya cargado: arranca al momento en cualquier emulador. |
| `<juego>.exe`, `<juego>-RF.exe` | Ejecutables para Windows con el emulador incluido (normal y con efecto RF). Ver [Ejecutables](binarios.md). |
| `<juego>.linux`, `<juego>-RF.linux`, `<juego>_infinity.linux` | Lo mismo para Linux, más la versión experimental. |

Los ejecutables (`.exe` y `.linux`) llevan el emulador Spectral, que no existe para macOS: compilando en macOS no se generan.
| `<juego>.cfg` | Configuración de teclas del modo consola (The Spectrum). |

## ZX Spectrum Next

| Fichero | Qué es |
|---|---|
| `<juego>.nex` | El juego para Next (y emuladores como CSpect o ZEsarUX). Ver [Motor ZX Spectrum Next](next.md). |
| `<juego>.cfg` | Configuración de teclas del modo consola. |

## Cintas TZX

Solo en ZX Spectrum 128K. Los TZX no se generan en la compilación normal: se piden con **Jugar y compilar → Compilar TZX**, que avisa antes porque hace una compilación completa y, además, compila el programa principal otra vez (tarda más).

Antes de compilar pregunta (y recuerda la elección):

* **Con pantalla de carga**: sin ella, los TZX no cargan la pantalla (`LOAD ""SCREEN$`) y cada uno ahorra unos 50 segundos. El turbo experimental necesita la pantalla de carga: sin ella no se genera.
* **Generar también los TZX turbo**: sin turbo solo se hace `<juego>.tzx` y no hace falta compilar el programa otra vez (tarda lo mismo que una compilación normal).

| Fichero | Carga | Tiempo (juego de ejemplo) |
|---|---|---|
| `<juego>.tzx` | Igual que el TAP: todo con la ROM, a velocidad normal. | 11,5 min |
| `<juego>-turbo.tzx` | Cargador, pantalla de carga y programa principal a velocidad normal; el resto de bloques en turbo. | 5,6 min |
| `<juego>-turbo-experimental.tzx` | Como el anterior, pero el programa principal también en turbo. | 4,5 min |

### Cómo funciona la carga turbo

* Los bloques turbo van **al doble de velocidad** y **sin cabecera**: cada uno lleva su dirección y su longitud, y un tono guía corto. Es lo que más tiempo ahorra (cada cabecera de la cinta normal suma unos 5 segundos de tono guía).
* Los carga una rutina propia del juego (una copia de la de la ROM con los tiempos ajustados) en lugar de `LOAD "" CODE`. Por eso el TZX turbo usa su propia compilación del programa principal; el TAP, el `.z80` y los ejecutables usan la normal y no cambian.
* En el **experimental**, el cargador BASIC arranca primero un pequeño cargador turbo que carga el programa principal y salta a él.

### Cuándo usar cada uno

* **Spectrum real** (con cinta, TZXDuino, CASDuino o un reproductor de TZX): el turbo carga en menos de la mitad de tiempo.
* **Emuladores**: mejor el TAP o el `.z80`. Los emuladores cargan el TAP al instante, pero los bloques turbo se reproducen en tiempo real (salvo que el emulador acelere cargadores), así que en emulador el turbo puede tardar más.

Para probar la carga turbo como en una máquina real, en Fuse desactiva *Options → Media → Fast tape loading* y *Use tape traps*. Los TZX se pueden abrir en el emulador desde **Jugar y compilar → Ejecutar TZX… en emulador** (ver [Interfaz del lanzador](visual-interface.md)).

> **⚠ Carga turbo:** la carga turbo se ha probado en emulación, con contención de memoria y variaciones de velocidad de cinta del −10 % al +15 %, pero no en todo el hardware. El TZX experimental es el menos probado: si da problemas en tu máquina, usa el turbo normal o el TZX/TAP estándar.
