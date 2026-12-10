"""Graficas de ocupacion de los bancos del .nex de Next (output/memory-next-bank-N.png).

Las dibuja a partir del mapa de memoria que escribe NextNex.packageGame (output/next/next_memory.json),
con el mismo estilo que las de 128K (bin/memoryImageGenerator.py): una tarta por banco con lo que
contiene y lo que queda libre. Las muestra el visor de memoria (MemoryChartsView).
"""
import hashlib
import json
from pathlib import Path

from builder.NextNex import BANK_SIZE, MEMORY_FILE

CHART_PREFIX = "memory-next-bank-"
FREE_COLOR = "#999999"


def colorFor(name):
    """Color fijo para cada nombre (el mismo que usan las graficas de 128K)."""
    return "#" + hashlib.md5(name.encode()).hexdigest()[:6]


def chartPath(outputDir, bank):
    return Path(outputDir) / f"{CHART_PREFIX}{bank}.png"


def generate(outputDir):
    """Dibuja una grafica por banco del mapa de memoria. Devuelve los bancos dibujados."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    outputDir = Path(outputDir)
    for old in outputDir.glob(CHART_PREFIX + "*.png"):
        old.unlink()
    memoryFile = outputDir / MEMORY_FILE
    if not memoryFile.is_file():
        return []
    memory = json.loads(memoryFile.read_text(encoding="utf-8"))
    drawn = []
    for bank, entry in memory["bancos"].items():
        parts = [(name, size) for name, _address, size in entry["contenido"] if size > 0]
        used = sum(size for _name, size in parts)
        free = max(0, BANK_SIZE - used)
        labels = [f"{name} ({size} bytes)" for name, size in parts] + [f"Free-Memory ({free} bytes)"]
        values = [size for _name, size in parts] + [free]
        colors = [colorFor(name) for name, _size in parts] + [FREE_COLOR]
        fig, ax = plt.subplots()
        wedges, _texts, _autotexts = ax.pie(values, colors=colors, autopct="%1.1f%%", startangle=90)
        ax.axis("equal")
        title = f"Bank {bank}: {free} bytes free"
        if "elementos" in entry:
            count, limit = entry["elementos"]
            title += f" ({count} / {limit})"
        ax.set_title(title)
        ax.legend(wedges, labels, title="Contents", loc="center left", bbox_to_anchor=(1, 0, 0.5, 1))
        fig.savefig(chartPath(outputDir, bank), format="png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        drawn.append(int(bank))
    return drawn
