"""Empaquetador de ficheros .nex (formato V1.0 de ZX Spectrum Next).

Cabecera de 512 bytes (V1.0, igual que emulators/CSpect/TileTest/TileTest.nex) seguida de los bancos de 16K presentes, en este orden:
primero 5, 2 y 0 (memoria principal) y después el resto en orden ascendente.
Sigue el mismo esquema que z88dk (appmake/zx-util.c, zxn_nex).
"""
import json
import re
import struct
import sys
from pathlib import Path

from configuration.project import SRC_ROOT

HEADER_SIZE = 512
BANK_SIZE = 16384
MAX_BANK = 111
MAIN_BANKS = (5, 2, 0)
BANK_BITMASK_OFFSET = 18
NEXT_VERSION = b"V1.0"


def bankOrder(banks):
    """Orden de escritura de los bancos: 5, 2, 0 y luego el resto ascendente."""
    main = [b for b in MAIN_BANKS if b in banks]
    others = sorted(b for b in banks if b not in MAIN_BANKS)
    return main + others


LOADING_LAYER2_SIZE = 512 + 49152   # paleta y pixeles de una pantalla de carga de Layer 2


def loadingBarColour(loading):
    """Indice del color mas claro que usa la pantalla de carga (paleta de 512 bytes + pixeles)."""
    def light(index):
        first, second = loading[2 * index], loading[2 * index + 1]
        return (first >> 5) + ((first >> 2) & 7) + (((first & 3) << 1) | (second & 1))
    return max(set(loading[512:]), key=light)


def buildHeader(banks, sp, pc, border=0, loading=None):
    """Genera la cabecera de 512 bytes.

    banks: dict {numero_banco: bytes(16384)}
    sp, pc: registros SP y PC iniciales
    border: color del borde (0-7)
    loading: pantalla de carga de Layer 2 (paleta de 512 bytes + 49152 de pixeles) o None
    """
    for num, data in banks.items():
        if not 0 <= num <= MAX_BANK:
            raise ValueError("Banco fuera de rango: %d" % num)
        if len(data) != BANK_SIZE:
            raise ValueError("El banco %d mide %d bytes (deben ser %d)" % (num, len(data), BANK_SIZE))

    header = bytearray(HEADER_SIZE)
    header[0:4] = b"Next"
    header[4:8] = NEXT_VERSION
    header[8] = 1 if any(num >= 48 for num in banks) else 0   # RAM_Required: necesita expansion
    header[9] = len(banks)                                    # NumBanksToLoad
    header[10] = 1 if loading else 0                          # LoadingScreen: bit 0 = Layer 2 con paleta
    if loading:
        header[130] = 1                                       # barra de carga (solo con pantalla de Layer 2)
        header[131] = loadingBarColour(loading)               # su color: indice de la paleta de la pantalla
    header[11] = border & 0x7                                 # BorderColour
    struct.pack_into("<H", header, 12, sp & 0xFFFF)           # SP
    struct.pack_into("<H", header, 14, pc & 0xFFFF)           # PC
    struct.pack_into("<H", header, 16, 0)                     # NumExtraFiles
    for num in banks:
        header[BANK_BITMASK_OFFSET + num] = 0xFF              # bitmask de bancos (0xFF = presente)
    return bytes(header)


def buildNex(banks, sp, pc, border=0, loading=None):
    """Devuelve el contenido completo del .nex como bytes: cabecera, pantalla de carga y bancos."""
    if not banks:
        raise ValueError("No hay bancos que empaquetar")
    if loading and len(loading) != LOADING_LAYER2_SIZE:
        raise ValueError("La pantalla de carga mide %d bytes (deben ser %d)" % (len(loading), LOADING_LAYER2_SIZE))
    out = bytearray(buildHeader(banks, sp, pc, border, loading))
    if loading:
        out += loading
    for num in bankOrder(banks):
        out += banks[num]
    return bytes(out)


def writeNex(path, banks, sp, pc, border=0, loading=None):
    with open(path, "wb") as f:
        f.write(buildNex(banks, sp, pc, border, loading))
    return path


# Disposicion de memoria del juego (la del 128K: ver targets/next/boriel/definitions.bas y dataLoader.bas)
NEXT_CODE_ORG = 0x6000          # -S de zxbc: el codigo empieza aqui
NEXT_CODE_END = 0xC000          # y llega como mucho hasta aqui (bancos 5 y 2); $C000 es la ventana de datos
NEXT_STACK_TOP = 0x6000         # la pila crece hacia abajo desde $5FFF (como el CLEAR 24575 del 128K)
NEXT_DATA_WINDOW = 0xC000       # los bancos de datos se paginan en $C000 (SetBank)
NEXT_BANK_GAME = 0              # gameBank: fx del beeper y files.bin
NEXT_BANK_MAPS = 1              # mapsBank: mapas comprimidos
NEXT_BANK_TEXTS = 3             # textsBank: textos de aventura, titulos de pantalla y mensajes
NEXT_BANK_MUSIC = 4             # musicBank: reproductor PT3 (bin/vtplayer.tap) y canciones
VTPLAYER_TAP = SRC_ROOT / "bin" / "vtplayer.tap"
NEXT_BANK_T0 = 6
NEXT_BANK_T1 = 7
# 8-11: Layer 2 (la pantalla de carga la deja el cargador en 8-10 o 9-11; el juego usa 8-10): no van datos
NEXT_BANK_S0 = 12
NEXT_BANK_S1 = 13

MEMORY_FILE = "next/next_memory.json"   # mapa de memoria del .nex (lo dibuja NextMemoryCharts)
# nombre de cada dato en el mapa de memoria
DATA_LABELS = {"BEEP_FX": "FX", "ENEMIES_DATA": "Game-data", "MAPS_DATA": "Maps", "TEXTS_DATA": "Texts",
               "SCREEN_TITLES_DATA": "Screen-Titles", "MESSAGES_DATA": "HUD-Messages", "VTPLAYER": "Vortex-Player",
               "MUSIC": "Ingame-Music", "MUSIC_TITLE": "Title-Music", "MUSIC_2": "Ingame-2-Music",
               "MUSIC_3": "Ingame-3-Music", "MUSIC_ENDING": "Ending-Music", "MUSIC_GAMEOVER": "GameOver-Music"}
# que hay en cada banco (el visor de memoria lo traduce)
BANK_KINDS = {5: "code_system", 2: "code", NEXT_BANK_GAME: "game", NEXT_BANK_MAPS: "maps",
              NEXT_BANK_TEXTS: "texts", NEXT_BANK_MUSIC: "music", NEXT_BANK_T0: "tiles_t0",
              NEXT_BANK_T1: "tiles_t1", NEXT_BANK_S0: "sprites_s0", NEXT_BANK_S1: "sprites_s1"}
LAYER2_BANKS = (8, 9, 10, 11)

CONFIG_ADDRESS = re.compile(r"const\s+(\w+)_ADDRESS\s+as\s+uinteger\s*=\s*(\d+)", re.IGNORECASE)


def readConfigAddresses(configPath):
    """Direcciones de config.bas (ConfigWriter): {"MAPS_DATA": 49152, ...}."""
    text = Path(configPath).read_text(encoding="utf-8", errors="replace")
    return {name: int(value) for name, value in CONFIG_ADDRESS.findall(text)}


def tapData(tapPath):
    """Datos de los bloques de datos (flag $FF) de un .tap, sin flag ni checksum."""
    raw = Path(tapPath).read_bytes()
    data, pos = bytearray(), 0
    while pos + 2 <= len(raw):
        length = raw[pos] | raw[pos + 1] << 8
        block = raw[pos + 2:pos + 2 + length]
        if block and block[0] == 0xFF:
            data += block[1:-1]
        pos += 2 + length
    return bytes(data)


def placeInBank(banks, bank, address, data, name):
    """Copia data en el banco 'bank' paginado en $C000, en la direccion address."""
    offset = address - NEXT_DATA_WINDOW
    if offset < 0 or offset + len(data) > BANK_SIZE:
        raise ValueError("%s (%d bytes en $%04X) no cabe en el banco %d" % (name, len(data), address, bank))
    content = banks.setdefault(bank, bytearray(BANK_SIZE))
    content[offset:offset + len(data)] = data


def packageGame(outputDir, nexPath):
    """Empaqueta output/main.bin, los datos del juego (config.bas) y los graficos de output/next/ en un .nex."""
    outputDir = str(outputDir).rstrip("/") + "/"
    with open(outputDir + "main.bin", "rb") as f:
        code = f.read()
    codeSpace = NEXT_CODE_END - NEXT_CODE_ORG
    if len(code) > codeSpace:
        raise ValueError("El codigo (%d bytes) no cabe entre $%04X y $%04X (%d bytes)"
                         % (len(code), NEXT_CODE_ORG, NEXT_CODE_END, codeSpace))

    # mapa de memoria: banco -> [nombre, direccion, bytes] de lo que hay dentro
    layout = {}

    def note(bank, name, address, size):
        if size:
            layout.setdefault(bank, []).append([name, address, size])

    # codigo: $6000-$7FFF en el banco 5 y $8000-$BFFF en el banco 2
    banks = {5: bytearray(BANK_SIZE), 2: bytearray(BANK_SIZE)}
    inBank5 = 0x8000 - NEXT_CODE_ORG
    banks[5][NEXT_CODE_ORG - 0x4000:NEXT_CODE_ORG - 0x4000 + min(len(code), inBank5)] = code[:inBank5]
    banks[2][:len(code[inBank5:])] = code[inBank5:]
    note(5, "ULA-Screen+System+Stack", 0x4000, NEXT_CODE_ORG - 0x4000)
    note(5, "Code", NEXT_CODE_ORG, min(len(code), inBank5))
    note(2, "Code", 0x8000, len(code) - inBank5)

    # datos del juego: los mismos bancos y direcciones que carga dataLoader.bas desde la cinta en 128K
    configPath = Path(outputDir + "config.bas")
    if configPath.is_file():
        addresses = readConfigAddresses(configPath)
        dataFiles = [
            (NEXT_BANK_GAME, "BEEP_FX", "fx.tap"),
            (NEXT_BANK_GAME, "ENEMIES_DATA", "files.bin"),          # files.bin empieza por enemies.bin.zx0
            (NEXT_BANK_MAPS, "MAPS_DATA", "map.bin.zx0"),
            (NEXT_BANK_TEXTS, "TEXTS_DATA", "texts.bin"),
            (NEXT_BANK_TEXTS, "SCREEN_TITLES_DATA", "screenTitles.bin"),
            (NEXT_BANK_TEXTS, "MESSAGES_DATA", "messages.bin"),
        ]
        # musica: solo si la build ha separado las canciones (musicEnabled); el reproductor va delante
        if Path(outputDir + "music.tap").is_file():
            dataFiles += [
                (NEXT_BANK_MUSIC, "VTPLAYER", str(VTPLAYER_TAP)),
                (NEXT_BANK_MUSIC, "MUSIC", "music.tap"),
                (NEXT_BANK_MUSIC, "MUSIC_TITLE", "music-title.tap"),
                (NEXT_BANK_MUSIC, "MUSIC_2", "music2.tap"),
                (NEXT_BANK_MUSIC, "MUSIC_3", "music3.tap"),
                (NEXT_BANK_MUSIC, "MUSIC_ENDING", "music-ending.tap"),
                (NEXT_BANK_MUSIC, "MUSIC_GAMEOVER", "music-gameover.tap"),
            ]
        for bank, name, fileName in dataFiles:
            path = Path(fileName) if Path(fileName).is_absolute() else Path(outputDir + fileName)
            if not path.is_file() or name not in addresses:
                continue
            data = tapData(path) if fileName.endswith(".tap") else path.read_bytes()
            placeInBank(banks, bank, addresses[name], data, fileName)
            note(bank, DATA_LABELS.get(name, name), addresses[name], len(data))

    def graphicsBank(fileName):
        with open(outputDir + "next/" + fileName, "rb") as f:
            data = f.read()
        if len(data) > BANK_SIZE:
            raise ValueError("%s no cabe en un banco de 16K" % fileName)
        return data.ljust(BANK_SIZE, b"\0")

    # T1 y S1 solo si el juego los usa (NextGraphics borra los que no: skip en build.py)
    for bank, fileName in ((NEXT_BANK_T0, "tiles_t0.bin"), (NEXT_BANK_T1, "tiles_t1.bin"),
                           (NEXT_BANK_S0, "sprites_s0.bin"), (NEXT_BANK_S1, "sprites_s1.bin")):
        if bank in (NEXT_BANK_T0, NEXT_BANK_S0) or Path(outputDir + "next/" + fileName).is_file():
            banks[bank] = graphicsBank(fileName)
    # tiles y sprites usados (next_graficos.json, de NextGraphics)
    graphicsManifest = Path(outputDir + "next/next_graficos.json")
    graphics = json.loads(graphicsManifest.read_text(encoding="utf-8")) if graphicsManifest.is_file() else {}
    counts = {}
    for suffix, bank, name, unit, limit in (("t0", NEXT_BANK_T0, "Tiles", 64, 256), ("t1", NEXT_BANK_T1, "Tiles", 64, 256),
                                            ("s0", NEXT_BANK_S0, "Sprites", 128, 128), ("s1", NEXT_BANK_S1, "Sprites", 128, 128)):
        if bank not in banks:
            continue
        count = graphics.get(suffix, {}).get("elementos", 0)
        note(bank, name, NEXT_DATA_WINDOW, count * unit)
        counts[str(bank)] = [count, limit]
    # pantallas de Layer 2 (builder/NextScreens.py): bancos 14 en adelante
    screensManifest = Path(outputDir + "next/next_screens.json")
    if screensManifest.is_file():
        screens = json.loads(screensManifest.read_text(encoding="utf-8"))
        for bank, fileName in screens["bancos"].items():
            banks[int(bank)] = graphicsBank(fileName)
        for name, info in screens["pantallas"].items():
            for part, (bank, address, size) in enumerate(info.get("bloques", [])):
                note(bank, name + ("-palette" if part == 0 else f"-{part}/3"), address, size)
    # pantalla de carga (NextScreens.convertLoading): el cargador la muestra en Layer 2 (bancos 8-11)
    loadingPath = Path(outputDir + "next/loading_screen.bin")
    loading = loadingPath.read_bytes() if loadingPath.is_file() else None
    writeMemoryMap(outputDir, banks, layout, counts, loading)
    return writeNex(nexPath, {bank: bytes(data) for bank, data in banks.items()}, NEXT_STACK_TOP, NEXT_CODE_ORG,
                    loading=loading)


def writeMemoryMap(outputDir, banks, layout, counts, loading):
    """Escribe MEMORY_FILE: que hay en cada banco del .nex (nombre, direccion, bytes) y un resumen."""
    memory = {"bancos": {}, "resumen": {
        "bancos": len(banks),
        "ram_ampliada": any(num >= 48 for num in banks),
        "pantalla_carga": bool(loading),
        "layer2": list(LAYER2_BANKS),
    }}
    for bank in bankOrder(banks):
        kind = BANK_KINDS.get(bank, "screens" if bank > max(LAYER2_BANKS) else "data")
        entry = {"tipo": kind, "contenido": layout.get(bank, [])}
        if str(bank) in counts:
            entry["elementos"] = counts[str(bank)]
        memory["bancos"][str(bank)] = entry
    (Path(outputDir) / MEMORY_FILE).write_text(json.dumps(memory, indent=4), encoding="utf-8")


def main(argv):
    """Uso de prueba: python -m builder.NextNex <salida.nex> <banco.bin>[:<numero>] ... (sp=0x8000 pc=0x8000)"""
    if len(argv) < 2:
        print("Uso: python -m builder.NextNex <salida.nex> <fichero.bin>:<banco> ...")
        return 1
    out = argv[0]
    banks = {}
    for spec in argv[1:]:
        fileName, _, num = spec.rpartition(":")
        with open(fileName, "rb") as f:
            banks[int(num)] = f.read().ljust(BANK_SIZE, b"\0")
    writeNex(out, banks, 0x8000, 0x8000)
    print("Escrito %s con %d bancos" % (out, len(banks)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
