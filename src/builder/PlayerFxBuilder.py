from pathlib import Path
import re
import shutil
import subprocess

from configuration.folders import FX_FOLDER, SRC_FOLDER, OUTPUT_FOLDER
from builder.BorielTools import borielCommand
from configuration.project import getProjectPlatformName


class PlayerFxBuilder:
    """Ensambla el player del beeper (targets/zx128/boriel/player.asm) con los fx del proyecto (assets/fx/fx.asm)
    en output/fx.tap. Se ejecuta en cada compilacion."""

    @classmethod
    def build(cls):
        BORIEL_PATH = Path(SRC_FOLDER, 'targets', 'zx128', 'boriel')
        TAP_PATH = Path('..', '..', '..', OUTPUT_FOLDER, 'fx.tap')   # relativo a targets/zx128/boriel/
        # player.asm incluye ../../../output/fx.asm: se copia el del proyecto activo
        fxPath = Path(SRC_FOLDER, OUTPUT_FOLDER, 'fx.asm')
        shutil.copy(Path(FX_FOLDER, 'fx.asm'), fxPath)
        if getProjectPlatformName() == "next":
            fxPath.write_text(cls.__scaleFx(fxPath.read_text(encoding="utf-8")), encoding="utf-8")
        # -f tap: con la 1.x, -t no genera la cabecera TAP (sale un binario sin mas)
        return subprocess.run(borielCommand("zxbasm") + ["-f", "tap", "-o", str(TAP_PATH), 'player.asm'],
                              cwd=str(BORIEL_PATH), capture_output=True, text=True)

    @staticmethod
    def __scaleFx(text):
        """Next va a 7 MHz: el player cuenta t-states, asi que todo sonaria al doble. Se compensa en los datos:
        tono (frames, frameLen, pitch, slide, duty) -> frameLen x2, pitch y slide /2;
        ruido (frames, frameLen, pitch | slide << 8) -> frameLen x2, pitch y slide x2 (muestras entre cambios)."""
        lines = text.splitlines()
        blockType = 0
        for i, line in enumerate(lines):
            m = re.match(r"\s*defb\s+(\d+)", line, re.I)
            if m:
                blockType = int(m.group(1))
                continue
            m = re.match(r"(\s*defw\s+)([\d,\s]+?)(\s*(;.*)?)$", line, re.I)
            if not m or blockType not in (1, 2):
                continue
            v = [int(x) for x in m.group(2).split(",")]
            v[1] = min(v[1] * 2, 65535)
            if blockType == 1 and len(v) == 5:
                v[2] = v[2] >> 1
                v[3] = ((v[3] - 65536 if v[3] > 32767 else v[3]) // 2) & 0xFFFF
            elif blockType == 2 and len(v) == 3:
                pitch = v[2] & 255 or 256
                slide = v[2] >> 8
                slide = slide - 256 if slide > 127 else slide
                v[2] = min(pitch * 2, 255) | (((slide * 2) & 255) << 8)
            lines[i] = m.group(1) + ",".join(str(x) for x in v) + m.group(3)
            blockType = 0
        return "\n".join(lines) + "\n"
