import sys
from pathlib import Path
import os
from builder.helper import *

class BinaryFilesToTapMerger:
    def execute(self, useBreakableTile, enableAdventureTexts, musicEnabled, screenAttrs):
        output_file = OUTPUT_FOLDER + "files.bin"

        if os.path.isfile(output_file):
            os.remove(output_file)

        tapAddress = INITIAL_ADDRESS
        input_files = []

        input_files += [
            OUTPUT_FOLDER + "enemies.bin.zx0",
            # OUTPUT_FOLDER + "sprites.bin",
            OUTPUT_FOLDER + "tiles.bin",
            OUTPUT_FOLDER + "tiles_attrs.bin",
            OUTPUT_FOLDER + "darktiles.bin",
            OUTPUT_FOLDER + "darktiles_attrs.bin",
            OUTPUT_FOLDER + "objectsInScreen.bin",
            OUTPUT_FOLDER + "screenOffsets.bin",
            OUTPUT_FOLDER + "enemiesInScreenOffsets.bin",
            OUTPUT_FOLDER + "animatedTilesInScreen.bin",
            OUTPUT_FOLDER + "damageTiles.bin",
            OUTPUT_FOLDER + "enemiesPerScreen.bin",
            OUTPUT_FOLDER + "screenObjects.bin",
            OUTPUT_FOLDER + "screensStatus.bin",
            OUTPUT_FOLDER + "decompressedEnemiesScreen.bin",
            # OUTPUT_FOLDER + "map.bin.zx0",
            # OUTPUT_FOLDER + "decompressedMap.bin"
        ]

        if os.path.isfile(OUTPUT_FOLDER + "enemiesInitialLife.bin"):
            input_files.append(OUTPUT_FOLDER + "enemiesInitialLife.bin")
        
        if os.path.isfile(OUTPUT_FOLDER + "enemyBullets.bin"):
            input_files.append(OUTPUT_FOLDER + "enemyBullets.bin")

        # mismo orden que Sizes (ConfigWriter calcula las direcciones en ese orden)
        if os.path.isfile(OUTPUT_FOLDER + "arcadeStartPositions.bin"):
            input_files.append(OUTPUT_FOLDER + "arcadeStartPositions.bin")
            
        if enableAdventureTexts and os.path.isfile(OUTPUT_FOLDER + "textsCoord.bin"):
            input_files.append(OUTPUT_FOLDER + "textsCoord.bin")


        if screenAttrs and os.path.isfile(OUTPUT_FOLDER + "screenAttributes.bin"):
            input_files.append(OUTPUT_FOLDER + "screenAttributes.bin")

        if os.path.isfile(OUTPUT_FOLDER + "customFont.fnt"):
            input_files.append(OUTPUT_FOLDER + "customFont.fnt")

        concatenateFiles(output_file, input_files)

        # Los fx van siempre al principio del banco del juego (el player esta ensamblado para
        # $C000) y los datos detras: si no caben juntos en el banco, no se puede compilar.
        fxSize = os.path.getsize(OUTPUT_FOLDER + "fx.tap")
        dataSize = os.path.getsize(output_file)
        if fxSize + dataSize > MEMORY_BANK_SIZE:
            print("\n\n========================================================")
            print("ERROR: Bank 0 is full: FX (" + str(fxSize) + " bytes) + game data (" + str(dataSize) + " bytes) = " +
                  str(fxSize + dataSize) + " bytes, the bank has " + str(MEMORY_BANK_SIZE))
            print("Reduce the FX, tiles, enemies, objects or screens")
            print("========================================================\n")
            sys.exit(1)
        tapAddress += fxSize

        runCommand("bin2tap " + output_file + " " + OUTPUT_FOLDER + "files.tap " + str(tapAddress))
