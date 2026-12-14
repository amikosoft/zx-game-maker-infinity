import os
from pathlib import Path
import subprocess

from builder.helper import ASSETS_FOLDER

MUSIC_FOLDER = Path(ASSETS_FOLDER, "music")

class MusicSetup:

    def __tapsplitCommandByOS(self):
        from builder.PythonTools import FROZEN, toolShell
        if FROZEN:
            return toolShell("tapsplit") + " --outdir output "
        if os.name == "nt":
            return r"py .\venv\Scripts\tapsplit --outdir output "
        else:
            return "tapsplit --outdir output "
        
    def splitSongs(self):
        musicFile = Path(MUSIC_FOLDER, "music.tap")
        if musicFile.is_file():
            tapsplitCommand = self.__tapsplitCommandByOS() + str(musicFile)
            subprocess.run(tapsplitCommand, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            os.rename("output/music-001.tap", "output/music.tap")

        titleMusicFile = Path(MUSIC_FOLDER, "title.tap")
        if titleMusicFile.is_file():
            tapsplitCommand = self.__tapsplitCommandByOS() + str(titleMusicFile)
            subprocess.run(tapsplitCommand, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            os.rename("output/title-000.tap", "output/vtplayer.tap")
            os.rename("output/title-001.tap", "output/music-title.tap")

        musicFile = Path(MUSIC_FOLDER, "music2.tap")
        if musicFile.is_file():
            tapsplitCommand = self.__tapsplitCommandByOS() + str(musicFile)
            subprocess.run(tapsplitCommand, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            os.rename("output/music2-001.tap", "output/music2.tap")
        
        musicFile = Path(MUSIC_FOLDER, "music3.tap")
        if musicFile.is_file():
            tapsplitCommand = self.__tapsplitCommandByOS() + str(musicFile)
            subprocess.run(tapsplitCommand, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            os.rename("output/music3-001.tap", "output/music3.tap")
        
        musicFile = Path(MUSIC_FOLDER, "ending.tap")
        if musicFile.is_file():
            tapsplitCommand = self.__tapsplitCommandByOS() + str(musicFile)
            subprocess.run(tapsplitCommand, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            os.rename("output/ending-001.tap", "output/music-ending.tap")
        
        musicFile = Path(MUSIC_FOLDER, "gameover.tap")
        if musicFile.is_file():
            tapsplitCommand = self.__tapsplitCommandByOS() + str(musicFile)
            subprocess.run(tapsplitCommand, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            os.rename("output/gameover-001.tap", "output/music-gameover.tap")