from pathlib import Path
import shutil
import subprocess

from configuration.folders import FX_FOLDER, SRC_FOLDER, OUTPUT_FOLDER
from builder.BorielTools import findBorielTool


class PlayerFxBuilder:
    """Ensambla el player del beeper (targets/zx128/boriel/player.asm) con los fx del proyecto (assets/fx/fx.asm)
    en output/fx.tap. Se ejecuta en cada compilacion."""

    @classmethod
    def build(cls):
        BORIEL_PATH = Path(SRC_FOLDER, 'targets', 'zx128', 'boriel')
        TAP_PATH = Path('..', '..', '..', OUTPUT_FOLDER, 'fx.tap')   # relativo a targets/zx128/boriel/
        # player.asm incluye ../../../output/fx.asm: se copia el del proyecto activo
        shutil.copy(Path(FX_FOLDER, 'fx.asm'), Path(SRC_FOLDER, OUTPUT_FOLDER, 'fx.asm'))
        # -f tap: con la 1.x, -t no genera la cabecera TAP (sale un binario sin mas)
        return subprocess.run([findBorielTool("zxbasm"), "-f", "tap", "-o", str(TAP_PATH), 'player.asm'],
                              cwd=str(BORIEL_PATH), capture_output=True, text=True)
