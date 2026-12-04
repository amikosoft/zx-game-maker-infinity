import os
import re

# Hoja de sprites del proyecto: assets/map/sprites.zxp (ZX-Paintbrush), filas de 16 sprites de 16x16.
# El numero de sprites sale del propio fichero; las balas (8x8) van detras de ellos.
SPRITE_SIZE = 16
# GuSprites calcula la entrada del indice con 8 bits: como mucho 128 sprites contando las balas
MAX_SPRITES = 128
MAX_BULLET_SPRITES = 10  # 4 del protagonista (sin animacion) + 2 frames de la bala enemiga + 4 de la espada
MAX_SPRITE_ROWS = (MAX_SPRITES - MAX_BULLET_SPRITES) // 16
ZXP_ATTR = "07"


def readZxp(path):
    """(lineas, salto de linea, indices de las lineas de bits, indices de las de atributos)."""
    with open(path, "r", newline="") as f:
        content = f.read()
    newline = "\r\n" if "\r\n" in content else "\n"
    lines = content.split(newline)
    if lines and lines[-1] == "":
        lines.pop()
    bits = [i for i, l in enumerate(lines) if l and set(l) <= {"0", "1"}]
    attrs = [i for i, l in enumerate(lines) if re.fullmatch(r"(?:[0-9A-Fa-f]{2} ?)+", l)]
    return lines, newline, bits, attrs


def spriteCount(zxpPath):
    """Sprites de 16x16 de la hoja (filas completas de 16 pixels de alto)."""
    lines, _, bits, _ = readZxp(zxpPath)
    if not bits:
        return 0
    columns = len(lines[bits[0]]) // SPRITE_SIZE
    return (len(bits) // SPRITE_SIZE) * columns


def addZxpRow(zxpPath):
    """Anade una fila de sprites vacia (16 lineas de pixels y 2 de atributos)."""
    lines, newline, bits, attrs = readZxp(zxpPath)
    width = len(lines[bits[0]])
    attrLine = " ".join([ZXP_ATTR] * (width // 8))
    lastBits = bits[-1]
    newBits = ["0" * width] * SPRITE_SIZE
    newAttrs = [attrLine] * (SPRITE_SIZE // 8)
    # primero los atributos (van detras), para no mover sus indices
    lastAttr = attrs[-1] if attrs else len(lines) - 1
    lines[lastAttr + 1:lastAttr + 1] = newAttrs
    lines[lastBits + 1:lastBits + 1] = newBits
    with open(zxpPath, "w", newline="") as f:
        f.write(newline.join(lines) + newline)
    return width // SPRITE_SIZE


def shiftGid(value, fromGid, delta):
    """Desplaza un gid de Tiled (respetando los bits de volteo) si es >= fromGid."""
    flags = value & 0xF0000000
    gid = value & 0x0FFFFFFF
    return (gid + delta) | flags if gid >= fromGid else value


def addTmxRow(tmxPath, columns):
    """Amplia el tileset 'sprites' de maps.tmx en una fila y desplaza los tilesets que van
    detras (firstgid) y los tiles del mapa / objetos que los usan."""
    with open(tmxPath, "r", encoding="utf-8", newline="") as f:
        content = f.read()

    m = re.search(r'<tileset firstgid="(\d+)" name="sprites"[^>]*>', content)
    if not m:
        raise ValueError("maps.tmx no tiene un tileset 'sprites'")
    spritesFirst = int(m.group(1))
    tag = m.group(0)
    count = int(re.search(r'tilecount="(\d+)"', tag).group(1))
    nextGid = spritesFirst + count
    newTag = re.sub(r'tilecount="\d+"', f'tilecount="{count + columns}"', tag)
    content = content[:m.start()] + newTag + content[m.end():]

    # altura de la imagen del tileset de sprites
    imgRe = re.compile(r'(<image source="sprites\.png" width="\d+" height=")(\d+)(")')
    content = imgRe.sub(lambda g: g.group(1) + str(int(g.group(2)) + SPRITE_SIZE) + g.group(3), content, count=1)

    # tilesets posteriores
    def shiftTileset(g):
        first = int(g.group(1))
        return g.group(0).replace(f'firstgid="{first}"', f'firstgid="{first + columns}"') if first >= nextGid else g.group(0)
    content = re.sub(r'<tileset firstgid="(\d+)"[^>]*>', shiftTileset, content)

    # datos del mapa (csv, con o sin chunks)
    def shiftCsv(g):
        data = re.sub(r"\d+", lambda n: str(shiftGid(int(n.group(0)), nextGid, columns)), g.group(2))
        return g.group(1) + data + g.group(3)
    content = re.sub(r'(<chunk x="[^>]*>)(.*?)(</chunk>)', shiftCsv, content, flags=re.S)
    content = re.sub(r'(<data encoding="csv">)([\d,\s]*?)(</data>)', shiftCsv, content, flags=re.S)

    # objetos con tile
    content = re.sub(r'(<object [^>]*\bgid=")(\d+)(")',
                     lambda g: g.group(1) + str(shiftGid(int(g.group(2)), nextGid, columns)) + g.group(3), content)

    with open(tmxPath, "w", encoding="utf-8", newline="") as f:
        f.write(content)
    return count + columns


def addSpriteRow(mapFolder):
    """Anade 16 sprites vacios al proyecto: sprites.zxp, maps.tmx y sprites.png.
    Devuelve el nuevo numero de sprites."""
    from builder import zxp2png
    zxpPath = os.path.join(mapFolder, "sprites.zxp")
    tmxPath = os.path.join(mapFolder, "maps.tmx")
    if spriteCount(zxpPath) // 16 + 1 > MAX_SPRITE_ROWS:
        raise ValueError(f"max {MAX_SPRITE_ROWS * 16}")
    columns = addZxpRow(zxpPath)
    addTmxRow(tmxPath, columns)
    zxp2png.generateSpritesPng(zxpPath, mapFolder)
    return spriteCount(zxpPath)
