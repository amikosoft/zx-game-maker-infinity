import os
import sys
from pathlib import Path
from builder.helper import MAP_FOLDER, OUTPUT_FOLDER, getUlaPlusValidation, screenDarkEnabled
from . import zxp2gus
from .zxbasic import findUlaPalette
from configuration.folders import TARGET


def keepPng(name):
    """En Next los PNG son el grafico del juego (se editan como PNG): si ya existen no se regeneran del .zxp."""
    exists = TARGET == "next" and Path(MAP_FOLDER + name + ".png").is_file()
    if exists:
        print("Keeping " + name + ".png (Next)")
    return exists


def tilesFile(name, ulaplus):
    """<name>_ulaplus.zxp si ulaPlusValidation esta activado y existe; si no, <name>.zxp."""
    if ulaplus:
        alternative = Path(MAP_FOLDER + name + "_ulaplus.zxp")
        if alternative.is_file():
            return str(alternative)
    return str(Path(MAP_FOLDER + name + ".zxp"))


def ulaPlusError(message):
    print("\n\n========================================================")
    print("ERROR: " + message)
    print("========================================================\n")
    sys.exit(1)


def checkUlaPlusTiles(tilesPath, normalPath):
    """Con ulaPlusValidation la paleta sale de los tiles: tienen que tenerla y el mismo formato que tiles.zxp."""
    with open(tilesPath, "r") as f:
        lines = f.read().splitlines()
    if findUlaPalette(lines) is None:
        ulaPlusError("ulaPlusValidation is enabled but " + Path(tilesPath).name + " has no ULAplus palette "
                     "(the palette is taken from the tiles). Save tiles_ulaplus.zxp (or tiles.zxp) with an "
                     "ULAplus palette in ZX-Paintbrush, or disable ulaPlusValidation.")
    if tilesPath != normalPath:
        def bitLines(path):
            with open(path, "r") as f:
                return sum(1 for l in f if l.strip() and set(l.strip()) <= {"0", "1"})
        if bitLines(tilesPath) != bitLines(normalPath):
            ulaPlusError(Path(tilesPath).name + " must have the same size as " + Path(normalPath).name +
                         " (" + str(bitLines(normalPath)) + " pixel lines, it has " + str(bitLines(tilesPath)) + ").")

class TilesGenerator:
    def execute(self):
        # con ulaPlusValidation se usan tiles_ulaplus.zxp / tiles_dark_ulaplus.zxp si existen
        ulaplus = getUlaPlusValidation()
        tilesPath = tilesFile("tiles", ulaplus)
        darkTilesPath = tilesFile("tiles_dark", ulaplus)
        if ulaplus:
            checkUlaPlusTiles(tilesPath, str(Path(MAP_FOLDER + "tiles.zxp")))
            if Path(tilesPath).name != "tiles.zxp":
                print("Using " + Path(tilesPath).name + " (ulaPlusValidation)")

        # os.system("zxp2gus -t tiles -i " + tilesPath + " -o " + MAP_FOLDER + " -f png")
        # os.system("zxp2gus -t tiles -i " + tilesPath + " -o output -f bin")
        if not keepPng("tiles"):
            zxp2gus.generate("tiles",tilesPath, MAP_FOLDER + '/tiles', "png", True)
        zxp2gus.generate("tiles",tilesPath, OUTPUT_FOLDER + '/tiles', "bin", True)


        if not keepPng("darktiles"):
            zxp2gus.generate("tiles",darkTilesPath, MAP_FOLDER + '/darktiles', "png", True)
        # tiles oscuros solo si el proyecto tiene pantallas oscuras (si no, ocupan ~2,3 KB en el TAP sin usarse)
        if screenDarkEnabled():
            zxp2gus.generate("tiles",darkTilesPath, OUTPUT_FOLDER + '/darktiles', "bin", True)
        else:
            for staleFile in ("darktiles.bin", "darktiles_attrs.bin"):
                if os.path.isfile(OUTPUT_FOLDER + staleFile):
                    os.remove(OUTPUT_FOLDER + staleFile)

        # tilesExtraPath = str(Path(MAP_FOLDER + "tiles_extra.zxp"))
        # zxp2gus.generate("tiles",tilesExtraPath, MAP_FOLDER, "png", True)