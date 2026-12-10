import os
import re
import shutil
import sys
from pathlib import Path
import time
sys.path.append(str(Path(__file__).resolve().parent / 'src'))

from builder.Builder import Builder 
from builder.PlayerFxBuilder import PlayerFxBuilder
from builder.helper import *
from builder.BorielTools import borielToolForShell, borielVersion, borielVersionNumber, findBorielTool
from configuration.project import SUPPORTED_PLATFORMS, getCurrentProjectName, incrementBuildNumber, saveBuildParameters
from configuration.folders import TARGET
from builder.NextGraphics import convertProject as convertNextGraphics
from builder.NextScreens import convertScreens as convertNextScreens
from builder.ScreensCompressor import gameScreenList
from builder.NextNex import packageGame

if os.getenv('VIRTUAL_ENV') is None:
    print("Please activate the virtual environment before running this script.")
    sys.exit(1)

verbose = False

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
    convertNextGraphics(MAP_FOLDER, OUTPUT_FOLDER + "next/", ConvertZXPToGuSprites.extraSprites(), front,
                        tileFlash=getMapProperty("nextTileFlash", True))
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
    runCommand(borielToolForShell("zxbc") + " -W160 -W170 -W130 -W190 -W150 -W100 -W140 -H 128 --heap-address 23755 -S 24576 -O 4 " + str(Path(source)) + arch + " --mmap " + str(Path(OUTPUT_FOLDER + "map.txt")) + " -D HIDE_LOAD_MSG -o " + str(Path(OUTPUT_FOLDER + "main.bin")))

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

def findBin2tapCmd():
    """Find bin2tap in different locations based on the OS."""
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
    snaBuild()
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

def build():
    global totalExecutionTime
    totalExecutionTime = 0

    # print("============================================")
    # print("=          ZXGM - Infinity                 =")
    # print("============================================")

    checkPlatform()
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
        executeFunction(distBuild, "Building TAP, Z80 and EXE files")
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
        print("Game compiled for Next with " + borielLabel + " (main.bin en output/). Graficos en output/next/. "
              "NEX generado en dist/.\n")
        return

    print("MEMORY USAGE:\n")

    sizes.printAllSizesByMemoryBankFor128(getMusicEnabled())

    print("\nFor more detailed information about memory check bank charts (png) in dist folder.\n")

    print("Game compiled for 128K with " + borielLabel + " successfully at projects/" + PROJECT_NAME + "/dist/" + getProjectFileName() + ".tap!.\n")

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
    global verbose
    import argparse

    parser = argparse.ArgumentParser(description="Build and manage the ZX Spectrum game project.")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show detailed output")
    
    args = parser.parse_args()
    verbose = args.verbose

    setVerbose(verbose) 

    build()

if __name__ == "__main__":
    main()
