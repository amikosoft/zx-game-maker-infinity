import os
from pathlib import Path
import subprocess

from builder.helper import ASSETS_FOLDER, BIN_FOLDER

MUSIC_FOLDER = Path(ASSETS_FOLDER, "music")


def _tapBlock(flag, data):
    """Bloque de cinta: longitud, flag, datos y checksum (XOR del flag y los datos)."""
    checksum = flag
    for byte in data:
        checksum ^= byte
    return (len(data) + 2).to_bytes(2, "little") + bytes([flag]) + data + bytes([checksum])


def pt3ToTap(pt3File):
    """Genera junto al .pt3 su .tap como lo exporta Vortex Tracker: el reproductor (bin/vtplayer.tap) y el
    modulo tal cual en un bloque CODE. La direccion de la cabecera da igual: el juego carga cada musica
    en su propia direccion."""
    pt3File = Path(pt3File)
    data = pt3File.read_bytes()
    name = pt3File.stem[:10].ljust(10).encode("ascii", "replace")
    header = bytes([3]) + name + len(data).to_bytes(2, "little") + (32768).to_bytes(2, "little") * 2
    player = Path(BIN_FOLDER, "vtplayer.tap").read_bytes()
    pt3File.with_suffix(".tap").write_bytes(player + _tapBlock(0, header) + _tapBlock(255, data))


def isCompiledPt3(pt3File):
    """PT3 binario (el que carga el juego). Vortex Tracker tambien guarda modulos de texto ("[Module]...")
    con extension .pt3: esos solo se pueden exportar desde Vortex Tracker."""
    data = Path(pt3File).read_bytes()
    return data.startswith((b"ProTracker 3", b"Vortex Tracker II")) and len(data) < 65536


def buildMusic():
    """Exporta a .tap las musicas (.pt3) del proyecto. Devuelve (exportadas, saltadas): las saltadas no son
    PT3 binarios y conservan su .tap."""
    built, skipped = [], []
    for song in sorted(MUSIC_FOLDER.glob("*.pt3")) if MUSIC_FOLDER.is_dir() else []:
        if isCompiledPt3(song):
            pt3ToTap(song)
            built.append(song.stem)
        else:
            skipped.append(song.stem)
    return built, skipped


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
        # las musicas sin .tap (p. ej. recien clonadas de git) se exportan desde su .pt3
        for song in MUSIC_FOLDER.glob("*.pt3") if MUSIC_FOLDER.is_dir() else []:
            if not song.with_suffix(".tap").is_file() and isCompiledPt3(song):
                pt3ToTap(song)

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