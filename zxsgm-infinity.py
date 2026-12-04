import os
import sys
from pathlib import Path
import subprocess

# Obtiene la ruta del script actual y cambia al subdirectorio src
script_dir = Path(__file__).resolve().parent
src_dir = script_dir / "src"
os.chdir(src_dir)

# Ejecuta launcher.py con el mismo intérprete de Python que ejecuta este script.
# El launcher sale con RESTART_EXIT_CODE al cambiar de proyecto para que se vuelva a lanzar.
RESTART_EXIT_CODE = 3
os.environ["ZXSGM_LAUNCHER_WRAPPED"] = "1"
while subprocess.run([sys.executable, "launcher.py"]).returncode == RESTART_EXIT_CODE:
    pass