from pathlib import Path
import shutil
from builder.helper import *

# la de carga no tiene variante ULAplus: se ve mientras carga la cinta, antes de poner la paleta
NO_ULAPLUS_SCREENS = {"loading"}


def gameScreenList(gameMode):
    """Pantallas del juego (sin la de carga). La de nivel completado solo en los modos arcade y levels (y vertical levels),
    donde sustituye al mensaje. La de textos de aventura solo si hay textos (tiled-build escribe textsCoord.bin)."""
    screens = ["title", "ending", "hud", "intro", "gameover", "gamemap", "credits",
               "redefine", "instructions", "hud2"]
    if os.path.isfile(OUTPUT_FOLDER + "textsCoord.bin"):
        screens.append("adventuretexts")
    if gameMode in ("arcade", "levels", "vertical levels"):
        screens.append("levelcomplete")
    return screens


def resolveScreen(screenName, gameLanguage, consoleMode, ulaplus=False):
    """Variante de una pantalla que se usa al compilar, o None si no hay ninguna.
    En modo consola: <nombre>_<idioma>_console, <nombre>_console; despues <nombre>_<idioma> y <nombre>.
    Con ulaPlusValidation, primero las mismas con _ulaplus al final (la paleta es la de los tiles)."""
    candidates = [screenName + "_" + gameLanguage, screenName]
    if consoleMode:
        candidates = [screenName + "_" + gameLanguage + "_console", screenName + "_console"] + candidates
    if ulaplus and screenName not in NO_ULAPLUS_SCREENS:
        candidates = [name + "_ulaplus" for name in candidates] + candidates
    return next((name for name in candidates if screenExists(name)), None)


class ScreensCompressor:
    def execute(self, screenList, gameLanguage, consoleMode, ulaplus=False):
        for screenName in screenList:
            source = resolveScreen(screenName, gameLanguage, consoleMode, ulaplus)
            if source:
                self.__compressScreen(source, screenName)

        # la pantalla de carga no se comprime, pero tambien admite variantes de idioma y consola
        loading = resolveScreen("loading", gameLanguage, consoleMode) or "loading"
        shutil.copy(SCREENS_FOLDER + loading + ".scr", OUTPUT_FOLDER + "loading.bin")

    def __compressScreen(self, screen_name, screen_output_name):
        runCommand(BIN_FOLDER + getZx0() + " " + SCREENS_FOLDER + screen_name + ".scr " + OUTPUT_FOLDER + screen_output_name + ".scr.zx0")