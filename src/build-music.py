import os
import sys
import time
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent / 'src'))

from builder.MusicSetup import buildMusic

if os.getenv('VIRTUAL_ENV') is None and not getattr(sys, "frozen", False):
    print("Please activate the virtual environment before running this script.")
    sys.exit(1)


def main():
    # cada musica (.pt3) del proyecto se exporta a su .tap (lo que carga el juego), como haria Vortex Tracker
    start = time.time()
    message = "Building music"
    print(message, end="", flush=True)
    songs, skipped = buildMusic()
    elapsed = f"{time.time() - start:.2f}s"
    print("." * (33 - len(message)) + "OK!" + " " * (8 - len(elapsed)) + elapsed, flush=True)
    print("Songs: " + (", ".join(songs) if songs else "-"))
    for name in skipped:
        print(f"WARNING: {name}.pt3 is a Vortex Tracker text module, not a compiled PT3: "
              f"export it from Vortex Tracker (its current {name}.tap is kept)")


if __name__ == "__main__":
    main()
