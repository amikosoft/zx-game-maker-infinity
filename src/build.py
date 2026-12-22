import os
import platform
import re
import shutil
import sys
from pathlib import Path
import time
sys.path.append(str(Path(__file__).resolve().parent / 'src'))

from builder.Builder import Builder 
from builder.PlayerFxBuilder import PlayerFxBuilder
from builder.helper import *
from builder.BorielTools import (BORIEL_DOWNLOADS, borielFolder, borielMinVersion, borielProblem, borielToolForShell,
                                  borielVersion, borielVersionNumber, findBorielTool)
from configuration.project import SUPPORTED_PLATFORMS, getCurrentProjectName, incrementBuildNumber, saveBuildParameters
from configuration.folders import TARGET
from builder.NextGraphics import convertProject as convertNextGraphics
from builder.NextScreens import convertScreens as convertNextScreens
from builder.ScreensCompressor import gameScreenList
from builder.NextNex import packageGame

if os.getenv('VIRTUAL_ENV') is None and not getattr(sys, "frozen", False):
    print("Please activate the virtual environment before running this script.")
    sys.exit(1)

verbose = False
tzx = False  # --tzx: ademas los TZX normal, turbo y turbo experimental (el turbo es otra compilacion de main con TURBO_LOAD)
tzxScreen = True  # --tzx-no-screen: los TZX sin pantalla de carga
tzxTurbo = True  # --tzx-no-turbo: solo el TZX normal (sin la segunda compilacion)

totalExecutionTime = 0

python_executable = str(Path(sys.executable)) + " "

TILED_SCRIPT = str(Path("bin/tiled-build.py"))

def tiledBuild():
    runPythonScript(TILED_SCRIPT)

def fxBuild():
    result = PlayerFxBuilder.build()
    if result.returncode != 0:
        print("\n\n========================================================")
        print("ERROR: the FX (assets/fx/fx.asm) could not be assembled")
        print((result.stdout + result.stderr).strip())
        print("========================================================\n")
        sys.exit(1)

def buildingFilesAndConfig():
    return Builder().execute()

def nextNexBuild():
    # empaqueta main.bin y los graficos en el .nex de Next (dist/)
    packageGame(OUTPUT_FOLDER, str(Path(DIST_FOLDER + getProjectFileName() + ".nex")))
    # graficas de ocupacion de cada banco del .nex para el visor de memoria
    from builder.NextMemoryCharts import generate as nextMemoryCharts
    nextMemoryCharts(OUTPUT_FOLDER)

def nextGraphicsBuild():
    # tiles y sprites de Next desde los PNG del proyecto: output/next/ (bancos T0/T1 y S0/S1 + paletas)
    # detras de los sprites de la hoja, los de 8x8 (balas, espada) con los mismos IDs que en 128K
    from builder.ConvertZXPToGuSprites import ConvertZXPToGuSprites
    # tiles de delante de los sprites (front..front_end de Tiled): config.bas, de tiled-build
    config = Path(OUTPUT_FOLDER + "config.bas").read_text(encoding="utf-8", errors="replace")
    first = re.search(r"#define FG_TILE_FIRST (\d+)", config)
    end = re.search(r"#define FG_TILE_END (\d+)", config)
    front = range(int(first.group(1)), int(end.group(1)) + 1) if first and end else range(0)
    # segundo juego de tiles (T1) y sprites alternativos (S1): solo si el juego los usa
    skip = ([] if screenDarkEnabled() else ["t1"]) + ([] if getSpritesAlt() else ["s1"])
    convertNextGraphics(MAP_FOLDER, OUTPUT_FOLDER + "next/", ConvertZXPToGuSprites.extraSprites(), front,
                        tileFlash=getMapProperty("nextTileFlash", True), skip=skip)
    # pantallas a todo color en Layer 2 (PNG de 256x192, o el .scr si no hay PNG): bancos 14 en adelante
    convertNextScreens(SCREENS_FOLDER, OUTPUT_FOLDER + "next/", gameScreenList(getGameMode()),
                       language=getGameLanguage(), console=getConsoleMode() != "No")

def compilingGame():
    if verbose:
        print("\nUsing " + borielVersion() + " (" + findBorielTool("zxbc") + ")")
    if TARGET == "next":
        # runtime de Next: libreria NextLibLite de Boriel, que solo existe con --arch zxnext
        source, arch = "targets/next/boriel/main.bas", " --arch zxnext"
    else:
        source, arch = "targets/zx128/boriel/main.bas", ""
    zxbc = (borielToolForShell("zxbc") + " -W160 -W170 -W130 -W190 -W150 -W100 -W140 -H 128 --heap-address 23755 -S 24576 -O 4 "
            + str(Path(source)) + arch + " -D HIDE_LOAD_MSG")
    runCommand(zxbc + " --mmap " + str(Path(OUTPUT_FOLDER + "map.txt")) + " -o " + str(Path(OUTPUT_FOLDER + "main.bin")))
    if tzx and tzxTurbo and TARGET != "next":
        # el main del TZX: dataLoader.bas con TurboLoad (functionsBas/turboLoad.bas) en vez de load "" CODE
        loader = Path("targets/zx128/boriel/functionsBas/dataLoader.bas").read_text(encoding="utf-8")
        loader = re.sub(r'load "" CODE *([A-Z_0-9]*)', lambda m: "TurboLoad(" + (m.group(1) or "0") + ")", loader)
        Path(OUTPUT_FOLDER + "dataLoaderTurbo.bas").write_text(
            "Declare Sub Fastcall TurboLoad(address As UInteger)\n" + loader, encoding="utf-8")
        runCommand(zxbc + " -D TURBO_LOAD -o " + str(Path(OUTPUT_FOLDER + "main_turbo.bin")))

def checkMemory():
    runPythonScript("bin/check-memory.py")

def tapsBuild():
    OUTPUT_FILE = str(Path(DIST_FOLDER + getProjectFileName() + ".tap"))
    bin2tap_cmd = findBin2tapCmd()
    
    runCommand(bin2tap_cmd + " " + str(Path("bin/loader.bin")) + " " + str(Path(OUTPUT_FOLDER + "loader.tap")) + " 10 --header \"" + getProjectName() + "\" --block_type 1")
    runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "loading.bin")) + " " + str(Path(OUTPUT_FOLDER + "loading.tap")) + " 16384")
    runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "main.bin")) + " " + str(Path(OUTPUT_FOLDER + "main.tap")) + " 24576")

    runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "title.scr.zx0")) + " " + str(Path(OUTPUT_FOLDER + "title.tap")) + " 49152")
    runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "ending.scr.zx0")) + " " + str(Path(OUTPUT_FOLDER + "ending.tap")) + " 16384")
    runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "hud.scr.zx0")) + " " + str(Path(OUTPUT_FOLDER + "hud.tap")) + " 24576")

    input_files = [
        str(Path(OUTPUT_FOLDER + "loader.tap")),
        str(Path(OUTPUT_FOLDER + "loading.tap")),
        str(Path(OUTPUT_FOLDER + "main.tap")),
        # str(Path(ASSETS_FOLDER + "fx/fx.tap")),
        str(Path(OUTPUT_FOLDER + "files.tap")),
        str(Path(BIN_FOLDER + "vtplayer.tap")),
        str(Path(OUTPUT_FOLDER + "music.tap")),
        str(Path(OUTPUT_FOLDER + "music-title.tap")),
        str(Path(OUTPUT_FOLDER + "music2.tap")),
        str(Path(OUTPUT_FOLDER + "music3.tap")),
        str(Path(OUTPUT_FOLDER + "music-ending.tap")),
        str(Path(OUTPUT_FOLDER + "music-gameover.tap")),
        str(Path(OUTPUT_FOLDER + "title.tap")),
        str(Path(OUTPUT_FOLDER + "ending.tap")),
        str(Path(OUTPUT_FOLDER + "hud.tap")),
    ]

    # banco de músicas
    if not getMusicEnabled():
        input_files.remove(str(Path(BIN_FOLDER + "vtplayer.tap")))
        input_files.remove(str(Path(OUTPUT_FOLDER + "music.tap")))
        input_files.remove(str(Path(OUTPUT_FOLDER + "music-title.tap")))
        input_files.remove(str(Path(OUTPUT_FOLDER + "music2.tap")))
        input_files.remove(str(Path(OUTPUT_FOLDER + "music3.tap")))
        input_files.remove(str(Path(OUTPUT_FOLDER + "music-ending.tap")))
        input_files.remove(str(Path(OUTPUT_FOLDER + "music-gameover.tap")))
    else:
        if not musicExists("title"):
            input_files.remove(str(Path(OUTPUT_FOLDER + "music-title.tap")))
            
        if not musicExists("music2"):
            input_files.remove(str(Path(OUTPUT_FOLDER + "music2.tap")))

        if not musicExists("music3"):
            input_files.remove(str(Path(OUTPUT_FOLDER + "music3.tap")))
            
        if not musicExists("ending"):
            input_files.remove(str(Path(OUTPUT_FOLDER + "music-ending.tap")))
            
        if not musicExists("gameover"):
            input_files.remove(str(Path(OUTPUT_FOLDER + "music-gameover.tap")))

    # banco de scr
    if os.path.isfile(OUTPUT_FOLDER + "intro.scr.zx0"):
        runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "intro.scr.zx0")) + " " + str(Path(OUTPUT_FOLDER + "intro.tap")) + " 49152")
        input_files.append(OUTPUT_FOLDER + "intro.tap")
        
    if os.path.isfile(OUTPUT_FOLDER + "gameover.scr.zx0"):
        runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "gameover.scr.zx0")) + " " + str(Path(OUTPUT_FOLDER + "gameover.tap")) + " 49152")
        input_files.append(OUTPUT_FOLDER + "gameover.tap")
        
    if os.path.isfile(OUTPUT_FOLDER + "gamemap.scr.zx0"):
        runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "gamemap.scr.zx0")) + " " + str(Path(OUTPUT_FOLDER + "gamemap.tap")) + " 49152")
        input_files.append(OUTPUT_FOLDER + "gamemap.tap")

    if os.path.isfile(OUTPUT_FOLDER + "credits.scr.zx0"):
        runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "credits.scr.zx0")) + " " + str(Path(OUTPUT_FOLDER + "credits.tap")) + " 49152")
        input_files.append(OUTPUT_FOLDER + "credits.tap")
        
    if os.path.isfile(OUTPUT_FOLDER + "redefine.scr.zx0"):
        runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "redefine.scr.zx0")) + " " + str(Path(OUTPUT_FOLDER + "redefine.tap")) + " 49152")
        input_files.append(OUTPUT_FOLDER + "redefine.tap")

    if os.path.isfile(OUTPUT_FOLDER + "instructions.scr.zx0"):
        runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "instructions.scr.zx0")) + " " + str(Path(OUTPUT_FOLDER + "instructions.tap")) + " 49152")
        input_files.append(OUTPUT_FOLDER + "instructions.tap")

    if os.path.isfile(OUTPUT_FOLDER + "levelcomplete.scr.zx0"):
        runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "levelcomplete.scr.zx0")) + " " + str(Path(OUTPUT_FOLDER + "levelcomplete.tap")) + " 49152")
        input_files.append(OUTPUT_FOLDER + "levelcomplete.tap")

    if os.path.isfile(OUTPUT_FOLDER + "hud2.scr.zx0"):
        runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "hud2.scr.zx0")) + " " + str(Path(OUTPUT_FOLDER + "hud2.tap")) + " 49152")
        input_files.append(OUTPUT_FOLDER + "hud2.tap")

    if os.path.isfile(OUTPUT_FOLDER + "adventuretexts.scr.zx0"):
        runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "adventuretexts.scr.zx0")) + " " + str(Path(OUTPUT_FOLDER + "adventuretexts.tap")) + " 49152")
        input_files.append(OUTPUT_FOLDER + "adventuretexts.tap")

        
    # sprites (GuSprites) al principio del banco de sprites
    if os.path.isfile(OUTPUT_FOLDER + "sprites.bin"):
        runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "sprites.bin")) + " " + str(Path(OUTPUT_FOLDER + "sprites.tap")) + " 49152")
        input_files.append(OUTPUT_FOLDER + "sprites.tap")

    # banco de mapas
    runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "map.bin.zx0")) + " " + str(Path(OUTPUT_FOLDER + "mapsNew.tap")) + " 49152")
    input_files.append(OUTPUT_FOLDER + "mapsNew.tap")

    # para el banco de textos 
    if os.path.isfile(OUTPUT_FOLDER + "texts.bin"):
        runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "texts.bin")) + " " + str(Path(OUTPUT_FOLDER + "textsalt.tap")) + " 49152")
        input_files.append(OUTPUT_FOLDER + "textsalt.tap")

    # titulos de pantalla, detras de los textos en el mismo banco
    if os.path.isfile(OUTPUT_FOLDER + "screenTitles.bin"):
        runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "screenTitles.bin")) + " " + str(Path(OUTPUT_FOLDER + "screenTitles.tap")) + " 49152")
        input_files.append(OUTPUT_FOLDER + "screenTitles.tap")

    # mensajes del HUD, detras de los titulos en el mismo banco
    if os.path.isfile(OUTPUT_FOLDER + "messages.bin"):
        runCommand(bin2tap_cmd + " " + str(Path(OUTPUT_FOLDER + "messages.bin")) + " " + str(Path(OUTPUT_FOLDER + "messages.tap")) + " 49152")
        input_files.append(OUTPUT_FOLDER + "messages.tap")

    # fx (al principio del banco del juego): el ultimo bloque, como en dataLoader.bas
    input_files.append(str(Path(OUTPUT_FOLDER + "fx.tap")))

    concatenateFiles(OUTPUT_FILE, input_files)

# pulsos de los bloques turbo (T-states): tono guia y sincronismo de la ROM, bits a doble velocidad.
# Van ligados a los contadores de TurboLoad (functionsBas/turboLoad.bas).
TZX_TURBO = {"pilot": 2168, "sync1": 667, "sync2": 735, "zero": 427, "one": 855, "pilot_pulses": 500, "pause": 50}

def tapBlocks(path):
    """Los bloques de un TAP, cada uno con su flag y su checksum."""
    data, blocks, pos = Path(path).read_bytes(), [], 0
    while pos + 2 <= len(data):
        length = int.from_bytes(data[pos:pos + 2], "little")
        blocks.append(data[pos + 2:pos + 2 + length])
        pos += 2 + length
    return blocks

def tzxBuild():
    """Los TZX del juego.
    <juego>.tzx: como el TAP, bloques estandar de la ROM.
    <juego>-turbo.tzx: cargador, pantalla de carga y main (el compilado con TURBO_LOAD) como bloques
    estandar; el resto, como bloques turbo sin cabecera (direccion, longitud, datos y xor) que lee TurboLoad.
    <juego>-turbo-experimental.tzx: tambien main en turbo. El cargador BASIC arranca en vez de main un
    cargador turbo (targets/zx128/boriel/turboMainLoader.asm, en $C000) que carga main y salta a el.
    Sin pantalla de carga (--tzx-no-screen) el cargador BASIC va sin LOAD ""SCREEN$ y no se hace el
    experimental; sin turbo (--tzx-no-turbo) solo se hace el normal."""
    def standard(block, pause=1000):
        return b"\x10" + pause.to_bytes(2, "little") + len(block).to_bytes(2, "little") + block

    def turbo(address, payload, last=False):
        stream = bytearray(address + len(payload).to_bytes(2, "little") + payload)
        check = 0
        for byte in stream:
            check ^= byte
        stream.append(check)
        if last:
            stream.append(0)  # relleno: da el ultimo flanco del checksum aunque la cinta acabe ahi
        t = TZX_TURBO
        fields = [t["pilot"], t["sync1"], t["sync2"], t["zero"], t["one"], t["pilot_pulses"]]
        return (b"\x11" + b"".join(v.to_bytes(2, "little") for v in fields) + b"\x08"
                + t["pause"].to_bytes(2, "little") + len(stream).to_bytes(3, "little") + stream)

    def write(suffix, content):
        Path(DIST_FOLDER + getProjectFileName() + suffix).write_bytes(b"ZXTape!\x1a\x01\x14" + content)

    def basicLoader(header, data, usr=None):
        """El cargador BASIC (cabecera y datos), sin LOAD ""SCREEN$ si no hay pantalla de carga y, con usr,
        con RANDOMIZE USR usr en vez de 24576."""
        program = data[1:-1]
        if not tzxScreen:
            program = program.replace(b"\x00\x28\x05\x00\xef\x22\x22\xaa\x0d", b"")  # linea 40 LOAD ""SCREEN$
        if usr is not None:
            program = program.replace(b"24576\x0e\x00\x00\x00\x60\x00",
                                      b"%d\x0e\x00\x00\x00" % usr + usr.to_bytes(2, "little") + b"\x00")
        size = len(program).to_bytes(2, "little")
        header = header[:12] + size + header[14:16] + size + header[18:-1]  # longitud y longitud del programa
        return [checked(header), checked(b"\xff" + program)]

    def checked(block):
        check = 0
        for byte in block:
            check ^= byte
        return block + bytes([check])

    blocks = tapBlocks(DIST_FOLDER + getProjectFileName() + ".tap")
    if b"\x00\x28\x05\x00\xef\x22\x22\xaa\x0d" not in blocks[1] or b"24576\x0e\x00\x00\x00\x60\x00" not in blocks[1]:
        print("\nWARNING: bin/loader.bin is not the expected loader: TZX files not built")
        return
    loader = basicLoader(blocks[0], blocks[1])
    screen = blocks[2:4] if tzxScreen else []
    write(".tzx", b"".join(standard(block) for block in loader + screen + blocks[4:]))
    for suffix in ("-turbo.tzx", "-turbo-experimental.tzx"):
        stale = Path(DIST_FOLDER + getProjectFileName() + suffix)
        if stale.is_file():
            stale.unlink()  # de un Compilar TZX anterior: sin turbo no se dejan versiones viejas
    if not tzxTurbo:
        return

    # el resto de bloques (cabecera + datos) en turbo, con la direccion de la cabecera
    rest = blocks[6:]
    pairs = list(zip(rest[0::2], rest[1::2]))
    restTurbo = b"".join(turbo(header[14:16], data[1:-1], number == len(pairs))
                         for number, (header, data) in enumerate(pairs, 1))

    runCommand(findBin2tapCmd() + " " + str(Path(OUTPUT_FOLDER + "main_turbo.bin")) + " "
               + str(Path(OUTPUT_FOLDER + "main_turbo.tap")) + " 24576")
    mainTurbo = tapBlocks(OUTPUT_FOLDER + "main_turbo.tap")
    write("-turbo.tzx", b"".join(standard(block) for block in loader + screen + mainTurbo) + restTurbo)

    # experimental: LOAD ""CODE carga el cargador turbo de main y RANDOMIZE USR 49152 lo arranca.
    # Sin pantalla de carga no arranca (el cargador turbo de main falla y reinicia): no se genera.
    if not tzxScreen:
        print("\nNOTE: the experimental turbo TZX needs the loading screen: not built")
        return
    runCommand(borielToolForShell("zxbasm") + " " + str(Path("targets/zx128/boriel/turboMainLoader.asm"))
               + " -o " + str(Path(OUTPUT_FOLDER + "turboMainLoader.bin")))
    runCommand(findBin2tapCmd() + " " + str(Path(OUTPUT_FOLDER + "turboMainLoader.bin")) + " "
               + str(Path(OUTPUT_FOLDER + "turboMainLoader.tap")) + " 49152")
    experimental = basicLoader(blocks[0], blocks[1], 49152) + screen + tapBlocks(OUTPUT_FOLDER + "turboMainLoader.tap")
    write("-turbo-experimental.tzx", b"".join(standard(block) for block in experimental)
          + turbo((24576).to_bytes(2, "little"), mainTurbo[1][1:-1]) + restTurbo)

def findBin2tapCmd():
    """Find bin2tap in different locations based on the OS."""
    from builder.PythonTools import FROZEN, toolShell
    if FROZEN:
        return toolShell("bin2tap")
    # First, try to find it in PATH
    bin2tap_cmd = shutil.which("bin2tap")
    if bin2tap_cmd:
        return bin2tap_cmd
    
    # Try platform-specific locations in virtual environment
    venv_path = os.getenv('VIRTUAL_ENV')
    if venv_path:
        if os.name == 'nt':  # Windows
            scripts_path = os.path.join(venv_path, 'Scripts', 'bin2tap.exe')
            if os.path.isfile(scripts_path):
                return scripts_path
            scripts_path = os.path.join(venv_path, 'Scripts', 'bin2tap')
            if os.path.isfile(scripts_path):
                return scripts_path
        else:  # Linux/Mac
            bin_path = os.path.join(venv_path, 'bin', 'bin2tap')
            if os.path.isfile(bin_path):
                return bin_path
    
    # Try local bin folder
    local_bin_path = os.path.join('bin', 'bin2tap')
    if os.path.isfile(local_bin_path):
        return local_bin_path
    
    # Fallback - assume it's in PATH
    return "bin2tap"

def findTap2snaCmd():
    """Find tap2sna.py in different locations based on the OS."""
    from builder.PythonTools import FROZEN
    if FROZEN:
        return "tap2sna"
    # First, try to find it in PATH
    tap2sna_cmd = shutil.which("tap2sna.py")
    if tap2sna_cmd:
        return tap2sna_cmd
    
    # Try platform-specific locations in virtual environment
    venv_path = os.getenv('VIRTUAL_ENV')
    if venv_path:
        if os.name == 'nt':  # Windows
            scripts_path = os.path.join(venv_path, 'Scripts', 'tap2sna.py')
            if os.path.isfile(scripts_path):
                return scripts_path
        else:  # Linux/Mac
            bin_path = os.path.join(venv_path, 'bin', 'tap2sna.py')
            if os.path.isfile(bin_path):
                return bin_path
    
    # Try local bin folder
    local_bin_path = os.path.join('bin', 'tap2sna.py')
    if os.path.isfile(local_bin_path):
        return local_bin_path
    
    # Fallback to module-based approach
    return "-m skoolkit.tap2sna"

def snaBuild():
    tap2sna_cmd = findTap2snaCmd()
    
    if tap2sna_cmd.startswith('-m'):
        if verbose:
            print(f"Using module-based tap2sna: {tap2sna_cmd}")
    else:
        if verbose:
            print(f"Using tap2sna.py from: {tap2sna_cmd}")
    
    runPythonScript([
        tap2sna_cmd,
        "--sim-load-config",
        "machine=128",
        str(Path(DIST_FOLDER + getProjectFileName() + ".tap")),
        str(Path(DIST_FOLDER + getProjectFileName() + ".z80")),
    ])

def exeBuild():
    concatenateFiles(str(Path(DIST_FOLDER + getProjectFileName() + ".exe")), [str(Path("bin/spectral.exe")), str(Path(DIST_FOLDER + getProjectFileName() + ".z80"))])
    concatenateFiles(str(Path(DIST_FOLDER + getProjectFileName() + "-RF.exe")), [str(Path("bin/spectral-rf.exe")), str(Path(DIST_FOLDER + getProjectFileName() + ".z80"))])

def linuxBuild():
    concatenateFiles(str(Path(DIST_FOLDER + getProjectFileName() + "-RF.linux")), [str(Path("bin/spectral-rf.linux")), str(Path(DIST_FOLDER + getProjectFileName() + ".z80"))])
    concatenateFiles(str(Path(DIST_FOLDER + getProjectFileName() + ".linux")), [str(Path("bin/spectral.linux")), str(Path(DIST_FOLDER + getProjectFileName() + ".z80"))])    
    concatenateFiles(str(Path(DIST_FOLDER + getProjectFileName() + "_infinity.linux")), [str(Path("bin/SpectralExp.linux")), str(Path(DIST_FOLDER + getProjectFileName() + ".z80"))])
    
    if os.name != 'nt':
        runCommand("chmod +x " + str(Path(DIST_FOLDER + getProjectFileName() + "-RF.linux")))
        runCommand("chmod +x " + str(Path(DIST_FOLDER + getProjectFileName() + ".linux")))
        runCommand("chmod +x " + str(Path(DIST_FOLDER + getProjectFileName() + "_infinity.linux")))

def consoleConfig():
    shutil.copy(KEYS_FILE, DIST_FOLDER + getProjectFileName() + ".cfg")

def distBuild():
    tapsBuild()
    if tzx:
        tzxBuild()
    snaBuild()
    if platform.system() != "Darwin":
        # ejecutables del juego con Spectral: no hay Spectral para macOS
        exeBuild()
        linuxBuild()
    consoleConfig()

    

def removeTempFiles():
    for file in os.listdir("output"):
        if file.endswith(".zx0") or file.endswith(".bin") or file.endswith(".tap") or file.endswith(".bas"):
            os.remove(os.path.join("output", file))

def checkPlatform():
    # plataforma desconocida: se corta antes de tocar dist/ u output/
    if TARGET not in SUPPORTED_PLATFORMS:
        print("\n========================================================")
        print(f"ERROR: el proyecto «{getCurrentProjectName()}» es de la plataforma «{TARGET}», "
              f"que este motor no soporta ({', '.join(SUPPORTED_PLATFORMS)}).")
        print("========================================================\n")
        sys.exit(1)

def checkBoriel():
    # sin Boriel (o con uno anterior al minimo) no se puede compilar: se corta antes de tocar nada
    problem = borielProblem()
    if not problem:
        return
    print("\n========================================================")
    if problem == "old":
        print(f"ERROR: Boriel {borielVersionNumber()} ({borielFolder()}) is too old: {borielMinVersion()} or newer is required.")
    else:
        print(f"ERROR: Boriel ZX Basic not found in {borielFolder()}")
    print(f"Download the binary distribution for your system ({borielMinVersion()} or newer) from:")
    print(f"  {BORIEL_DOWNLOADS}")
    print(f"and unpack it into {borielFolder()} so that zxbc is in that folder.")
    print("========================================================\n")
    sys.exit(1)

def build():
    global totalExecutionTime
    totalExecutionTime = 0
    buildStart = time.time() - 1  # margen por la resolucion de la fecha de los ficheros

    # print("============================================")
    # print("=          ZXGM - Infinity                 =")
    # print("============================================")

    checkPlatform()
    checkBoriel()
    executeFunction(removeTempFiles, "Removing temporary files")
    executeFunction(tiledExport, "Exporting game from Tiled")
    executeFunction(tiledBuild, "Building Tiled maps")
    executeFunction(fxBuild, "Building FX")  # beeper: el mismo en 128K y en Next
    sizes = executeFunction(buildingFilesAndConfig, "Building files and config")
    if TARGET == "next":
        executeFunction(nextGraphicsBuild, "Converting Next graphics")
    executeFunction(consoleConfig, "Configuring console")
    borielLabel = "Boriel " + borielVersionNumber()
    executeFunction(compilingGame, "Compiling game (" + borielLabel + ")")
    executeFunction(checkMemory, "Checking memory")
    if TARGET != "next":
        executeFunction(distBuild, "Building TAP, " + ("TZX, " if tzx else "") + "Z80"
                        + (" and EXE files" if platform.system() != "Darwin" else " files"))
    else:
        executeFunction(nextNexBuild, "Packaging .nex")
    # compilacion correcta: sube el numero de compilacion del proyecto (la version semver no cambia sola)
    build = incrementBuildNumber(getCurrentProjectName())
    saveBuildParameters(getCurrentProjectName(), build)  # copia de los parametros para volver a esta compilacion
    if not verbose:
        executeFunction(removeTempFiles, "Removing temporary files")

    print("\nTotal execution time: " + f"{totalExecutionTime:.2f}s")

    print("============================================\n")

    if TARGET == "next":
        print("Game compiled for Next with " + borielLabel + " successfully.")
        printBuiltFiles(buildStart)
        return

    print("MEMORY USAGE:\n")

    sizes.printAllSizesByMemoryBankFor128(getMusicEnabled())

    print("\nFor more detailed information about memory check bank charts (png) in dist folder.\n")

    print("Game compiled for 128K with " + borielLabel + " successfully.")
    printBuiltFiles(buildStart)

def printBuiltFiles(since):
    """La carpeta dist del proyecto y los ficheros del juego que ha generado esta compilacion (los de
    compilaciones anteriores, como los TZX, no salen)."""
    name = getProjectFileName()
    files = sorted(f for f in os.listdir(DIST_FOLDER)
                   if f.startswith(name) and os.path.getmtime(os.path.join(DIST_FOLDER, f)) >= since)
    print("Folder: projects/" + PROJECT_NAME + "/dist/")
    print("Files:  " + ", ".join(files) + "\n")

def executeFunction(function, message):
    global totalExecutionTime

    print(message, end="", flush=True)  # Forzar el vaciado del búfer
    start_time = time.time()
    result = function()
    end_time = time.time()
    elapsed_time = end_time - start_time
    totalExecutionTime += elapsed_time
    padding = 33 - len(message)

    elapsedTimeLenght = len(f"{elapsed_time:.2f}s")

    paddingElapsed = 8 - elapsedTimeLenght

    print("." * padding + "OK!" + " " * paddingElapsed + f"{elapsed_time:.2f}s", flush=True)  # Forzar el vaciado del búfer

    return result

def printSizes(sizes):
    print("Sizes:")

def main():
    global verbose, tzx, tzxScreen, tzxTurbo
    import argparse

    parser = argparse.ArgumentParser(description="Build and manage the ZX Spectrum game project.")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show detailed output")
    parser.add_argument("--tzx", action="store_true", help="Also build the TZX files: normal, turbo and experimental turbo (128K)")
    parser.add_argument("--tzx-no-screen", action="store_true", help="TZX files without the loading screen")
    parser.add_argument("--tzx-no-turbo", action="store_true", help="Only the normal TZX (no turbo ones)")

    args = parser.parse_args()
    verbose = args.verbose
    tzx = args.tzx
    tzxScreen = not args.tzx_no_screen
    tzxTurbo = not args.tzx_no_turbo

    setVerbose(verbose) 

    build()

if __name__ == "__main__":
    main()
