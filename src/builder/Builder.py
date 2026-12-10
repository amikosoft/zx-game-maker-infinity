from builder.ConvertZXPToGuSprites import ConvertZXPToGuSprites
from builder.ScreensCompressor import ScreensCompressor, gameScreenList
from builder.TilesGenerator import TilesGenerator
from builder.SpritesGenerator import SpritesGenerator
from builder.BinaryFilesToTapMerger import BinaryFilesToTapMerger
from builder.Sizes import Sizes
from builder.SizesGetter import SizesGetter
from builder.ChartGenerator import ChartGenerator
from builder.ConfigWriter import ConfigWriter
from builder.helper import *
from builder.MusicSetup import MusicSetup
from configuration.folders import TARGET

class Builder:
    def execute(self):
        useBreakableTile = getUseBreakableTile() and not getBulletDisableCollisions()
        enableAdventureTexts = getAdventureTexts()
        musicEnabled = getMusicEnabled()
        gameLanguage = getGameLanguage()
        consoleMode = getConsoleMode()

        # attrsEnabled = getAttrsEnabled()

        screenList = gameScreenList(getGameMode())
        ScreensCompressor().execute(screenList, gameLanguage, consoleMode != "No", getUlaPlusValidation())
        if TARGET == "next":
            # Next: tiles y sprites salen de los PNG (builder/NextGraphics.py, paso propio del build).
            # No hay hoja ZXP ni taps de 128K, y el runtime no escribe en targets/zx128. Las canciones
            # se separan como en 128K y NextNex las mete en el banco de musica del .nex.
            if musicEnabled:
                MusicSetup().splitSongs()
            BinaryFilesToTapMerger().execute(useBreakableTile, enableAdventureTexts, False, True, makeTap=False)
            sizes = SizesGetter(OUTPUT_FOLDER, useBreakableTile, enableAdventureTexts, musicEnabled, True, gameLanguage).execute()
            ConfigWriter(OUTPUT_FOLDER + "config.bas", INITIAL_ADDRESS, sizes).execute()
            return sizes
        TilesGenerator().execute()
        SpritesGenerator().execute()
        MusicSetup().splitSongs()
        ConvertZXPToGuSprites.convert()
        BinaryFilesToTapMerger().execute(useBreakableTile, enableAdventureTexts, musicEnabled, True)
        sizes = SizesGetter(OUTPUT_FOLDER, useBreakableTile, enableAdventureTexts, musicEnabled, True, gameLanguage).execute()
        ChartGenerator().execute(sizes, enableAdventureTexts, musicEnabled, useBreakableTile, True)
        ConfigWriter(OUTPUT_FOLDER + "config.bas", INITIAL_ADDRESS, sizes).execute()

        return sizes