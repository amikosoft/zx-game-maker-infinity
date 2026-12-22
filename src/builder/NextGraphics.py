"""Conversion de los PNG del proyecto a los bancos graficos de Next.

Diseno minimo (2 bancos de tiles y 2 de sprites):
  tiles.png        -> T0: tiles 8x8 a 8 bits (64 bytes por tile, hasta 256 tiles = 16K)
  darktiles.png    -> T1: igual que T0 (variante oscura)
  sprites.png      -> S0: sprites 16x16 a 4 bits (128 bytes por sprite, hasta 128 = 16K)
  sprites_alt.png  -> S1: igual que S0 (juego alternativo)

Paleta: cada color del PNG se redondea a 3 bits por canal (formato de 9 bits de Next).
  Tiles: una sola paleta para T0 y T1 (Layer 2 solo tiene una activa y el juego cambia de banco
  al entrar en una pantalla oscura): hasta 256 colores entre los dos, en el orden en que aparecen.
  Los tiles de delante (front..front_end de Tiled: FG_TILE_FIRST..FG_TILE_END) usan copias de sus
  colores con el bit de prioridad de Layer 2, que se pintan por encima de los sprites; el negro
  (fondo) no, para que el sprite se vea por los huecos del tile.
  Los tiles con FLASH en su atributo de tiles.zxp / tiles_dark.zxp (como en 128K) usan entradas
  propias para sus dos colores: cada una guarda su color y el del otro, y el juego las intercambia
  cada 16 fotogramas (nextFlash en nextgfx.bas).
  Sprites: indice 0 = transparente (alfa < 128); hasta 15 colores opacos por hoja.
  Detras de los sprites de la hoja van los de 8x8 (balas, espada: extras, de los .zxp) con los colores
  de su PNG (bullet.png, sword.png...: mismo orden de fotogramas) o, sin PNG, en blanco,
  cada uno en la esquina de un patron de 16x16: el patron N es el sprite N + 1 de GuSprites.

Salida (en la carpeta que se indique):
  tiles_t0.bin, tiles_t1.bin, palette_t0.bin (512 bytes, la de los dos bancos de tiles),
  sprites_s0.bin, palette_s0.bin (32 bytes), ...
  next_graficos.json con el numero de tiles/sprites y los colores de cada banco.

Uso: python -m builder.NextGraphics <carpeta assets/map> <carpeta salida>   (desde src/)
"""
import json
import sys
from pathlib import Path

from PIL import Image

TILE_SIZE = 8
TILE_BYTES = 64
TILES_PER_BANK = 256
SPRITE_SIZE = 16
SPRITE_BYTES = 128
SPRITES_PER_BANK = 128
BANK_SIZE = 16384
PALETTE_TILES = 256
PALETTE_SPRITES = 16
ALPHA_LIMIT = 128

# (PNG de origen, sufijo de salida, tipo)
# .zxp de cada banco de tiles: de sus atributos sale que tiles parpadean (FLASH)
TILE_ZXP = {"t0": "tiles.zxp", "t1": "tiles_dark.zxp"}

BANKS = [
    ("tiles.png", "t0", "tiles"),
    ("darktiles.png", "t1", "tiles"),
    ("sprites.png", "s0", "sprites"),
    ("sprites_alt.png", "s1", "sprites"),
]


def to9bit(r, g, b):
    """Color RGB de 8 bits a 3 bits por canal (0-7), al nivel mas cercano."""
    return tuple(round(c * 7 / 255) for c in (r, g, b))


def encode9bit(rgb3, priority=False):
    """Dos bytes de paleta de Next: RRRGGGBB y el bit 0 de azul (formato de NextReg $44). priority:
    bit 7 del segundo byte, prioridad de Layer 2 (el pixel se pinta por encima de los sprites)."""
    r, g, b = rgb3
    return bytes([(r << 5) | (g << 2) | (b >> 1), (b & 1) | (0x80 if priority else 0)])


def decode9bit(first, second):
    r, g, b = first >> 5, (first >> 2) & 7, ((first & 3) << 1) | (second & 1)
    return r, g, b


def to8bit(rgb3):
    """Valor RGB de 8 bits de un color de 3 bits por canal (para comprobaciones)."""
    return tuple(round(c * 255 / 7) for c in rgb3)


BACKGROUND = (0, 0, 0)     # color de fondo de los tiles: nunca lleva prioridad


def flashTiles(zxpPath, cols):
    """Numeros de los tiles (celdas de 8x8, cols por fila) con el bit FLASH en su atributo del .zxp."""
    if not zxpPath.is_file():
        return set()
    lines = [line.strip() for line in zxpPath.read_text(encoding="latin-1").splitlines()]
    bits = [line for line in lines if line and set(line) <= {"0", "1"}]
    attrs = [line.split() for line in lines if line and not set(line) <= {"0", "1"}
             and all(len(v) == 2 and all(c in "0123456789abcdefABCDEF" for c in v) for v in line.split())]
    if not bits:
        return set()
    zxpCols = len(bits[0]) // TILE_SIZE
    result = set()
    for row, values in enumerate(attrs[:len(bits) // TILE_SIZE]):
        for col, value in enumerate(values[:zxpCols]):
            if int(value, 16) & 0x80 and col < cols:
                result.add(row * cols + col)
    return result


def convertTiles(im, palette, front=range(0), flash=frozenset()):
    """Devuelve (datos del banco, numero de tiles). palette ((color 3 bits, prioridad, color con el que
    parpadea o None) -> indice) se comparte entre los bancos de tiles: se reutilizan sus colores y se le
    anaden los nuevos. front: numeros de los tiles de delante, cuyos colores (salvo el fondo) llevan
    prioridad. flash: numeros de los tiles que parpadean (alternan sus dos colores)."""
    width, height = im.size
    if width % TILE_SIZE or height % TILE_SIZE:
        raise ValueError(f"el PNG de tiles ({width}x{height}) debe ser multiplo de {TILE_SIZE}")
    cols, rows = width // TILE_SIZE, height // TILE_SIZE
    count = cols * rows
    if count > TILES_PER_BANK:
        raise ValueError(f"{count} tiles: un banco admite {TILES_PER_BANK} (16K a 8 bits)")

    pixels = bytearray()
    for tile in range(count):
        x0, y0 = (tile % cols) * TILE_SIZE, (tile // cols) * TILE_SIZE
        inFront = tile in front
        cell = [to9bit(*im.getpixel((x0 + x, y0 + y))[:3]) for y in range(TILE_SIZE) for x in range(TILE_SIZE)]
        partner = {}
        if tile in flash:
            colors = sorted(set(cell))
            if len(colors) == 2:
                partner = {colors[0]: colors[1], colors[1]: colors[0]}
            elif len(colors) > 2:
                print(f"  AVISO: el tile {tile} tiene FLASH pero {len(colors)} colores: solo parpadean los de 2")
        for rgb3 in cell:
            key = (rgb3, inFront and rgb3 != BACKGROUND, partner.get(rgb3))
            if key not in palette:
                if len(palette) == PALETTE_TILES:
                    raise ValueError("mas de 256 colores distintos entre los tiles normales y los oscuros "
                                     "(los de los tiles de delante y los que parpadean cuentan aparte)")
                palette[key] = len(palette)
            pixels.append(palette[key])

    return bytes(pixels).ljust(BANK_SIZE, b"\0"), count


EXTRA_COLOR = (7, 7, 7)    # color de los sprites de 8x8 sin PNG (los .zxp no tienen color)


def extraPixels(sprite, cache):
    """Pixeles (8x8, None = transparente) del sprite de 8x8 en su PNG (sprite.png = (ruta, fotograma),
    fotogramas de 8x8 de izquierda a derecha y de arriba abajo), o None si no hay PNG o no llega."""
    source = getattr(sprite, "png", None)
    if not source:
        return None
    path, frame = source
    if path not in cache:
        cache[path] = Image.open(path).convert("RGBA") if Path(path).is_file() else None
    im = cache[path]
    if im is None:
        return None
    cols = im.size[0] // 8
    if not cols or frame >= cols * (im.size[1] // 8):
        print(f"  AVISO: {Path(path).name} no tiene el fotograma {frame} de 8x8: se usa el .zxp en blanco")
        return None
    x0, y0 = (frame % cols) * 8, (frame // cols) * 8
    rows = []
    for y in range(8):
        row = []
        for x in range(8):
            r, g, b, a = im.getpixel((x0 + x, y0 + y))
            row.append(None if a < ALPHA_LIMIT else to9bit(r, g, b))
        rows.append(row)
    return rows


def convertSprites(im, extras=()):
    """Devuelve (datos de los sprites, bytes de paleta del bloque de 16, numero de sprites, colores).
    extras: sprites monocromo (builder.Sprite, data = filas de 0/1) que siguen a los de la hoja."""
    width, height = im.size
    if width % SPRITE_SIZE or height % SPRITE_SIZE:
        raise ValueError(f"el PNG de sprites ({width}x{height}) debe ser multiplo de {SPRITE_SIZE}")
    cols, rows = width // SPRITE_SIZE, height // SPRITE_SIZE
    count = cols * rows
    if count + len(extras) > SPRITES_PER_BANK:
        raise ValueError(f"{count} sprites + {len(extras)} de 8x8 (balas, espada): un banco admite "
                         f"{SPRITES_PER_BANK} (16K a 4 bits)")

    palette = {}          # color 3 bits -> indice 1..15 (0 = transparente)
    data = bytearray()
    for sprite in range(count):
        x0, y0 = (sprite % cols) * SPRITE_SIZE, (sprite // cols) * SPRITE_SIZE
        for y in range(SPRITE_SIZE):
            for x in range(0, SPRITE_SIZE, 2):
                nibbles = []
                for dx in (0, 1):
                    r, g, b, a = im.getpixel((x0 + x + dx, y0 + y))
                    if a < ALPHA_LIMIT:
                        nibbles.append(0)
                        continue
                    rgb3 = to9bit(r, g, b)
                    if rgb3 not in palette:
                        if len(palette) == PALETTE_SPRITES - 1:
                            raise ValueError("mas de 15 colores opacos en la hoja de sprites")
                        palette[rgb3] = len(palette) + 1
                    nibbles.append(palette[rgb3])
                data.append((nibbles[0] << 4) | nibbles[1])

    def colorIndex(rgb3):
        if rgb3 not in palette:
            if len(palette) == PALETTE_SPRITES - 1:
                raise ValueError("mas de 15 colores opacos entre la hoja de sprites y los de 8x8 "
                                 "(balas, espada: sus PNG o el blanco de los .zxp)")
            palette[rgb3] = len(palette) + 1
        return palette[rgb3]

    cache = {}
    for sprite in extras:
        # el de 8x8 en la esquina de un patron de 16x16: 8 bytes por fila (2 pixeles por byte)
        pixels = extraPixels(sprite, cache)
        for y in range(SPRITE_SIZE):
            nibbles = []
            for x in range(SPRITE_SIZE):
                if pixels is not None:
                    color = pixels[y][x] if y < 8 and x < 8 else None
                    nibbles.append(colorIndex(color) if color is not None else 0)
                else:
                    row = sprite.data[y] if y < sprite.height else []
                    nibbles.append(colorIndex(EXTRA_COLOR) if x < len(row) and row[x] else 0)
            for x in range(0, SPRITE_SIZE, 2):
                data.append((nibbles[x] << 4) | nibbles[x + 1])

    colors = [rgb for rgb, _ in sorted(palette.items(), key=lambda item: item[1])]
    paletteBytes = bytes(2) + b"".join(encode9bit(c) for c in colors)  # entrada 0 = transparente
    paletteBytes = paletteBytes.ljust(PALETTE_SPRITES * 2, b"\0")
    return bytes(data), paletteBytes, count + len(extras), colors


def convertProject(assetsMapDir, outDir, extras=(), front=range(0), tileFlash=True, skip=()):
    """Convierte los PNG que existan en assetsMapDir y escribe los ficheros en outDir. extras: sprites
    de 8x8 que van detras de cada hoja de sprites (ConvertZXPToGuSprites.extraSprites). front: numeros
    de los tiles que se pintan delante de los sprites. tileFlash: los tiles con FLASH en su .zxp
    parpadean (atributo nextTileFlash). skip: bancos ("t1", "s1") que el juego no usa y no se empaquetan."""
    assetsMapDir, outDir = Path(assetsMapDir), Path(outDir)
    outDir.mkdir(parents=True, exist_ok=True)
    report = {}
    tilePalette = {}      # (color 3 bits, prioridad) -> indice 0..255, comun a T0 y T1
    basArrays = ["' Generado por builder/NextGraphics.py: no editar",
                 "' Paletas de los bancos de Next (formato de NextReg $44, 2 bytes por color)"]
    for pngName, suffix, kind in BANKS:
        source = assetsMapDir / pngName
        if suffix in skip:
            # el juego no lo usa (skip: "t1" sin segundo juego de tiles, "s1" sin sprites alternativos):
            # sin su banco en el .nex (se borra el de una compilacion anterior)
            (outDir / f"{'tiles' if kind == 'tiles' else 'sprites'}_{suffix}.bin").unlink(missing_ok=True)
            (outDir / f"palette_{suffix}.bin").unlink(missing_ok=True)
            print(f"  {pngName}: no se usa, banco {suffix} omitido")
            continue
        if not source.is_file():
            print(f"  {pngName}: no existe, banco {suffix} omitido")
            continue
        im = Image.open(source).convert("RGBA")
        if kind == "tiles":
            flash = flashTiles(assetsMapDir / TILE_ZXP[suffix], im.size[0] // TILE_SIZE) if tileFlash else set()
            data, count = convertTiles(im, tilePalette, front, flash)
            if flash:
                print(f"  {pngName}: {len(flash)} tiles con FLASH")
            dataName = f"tiles_{suffix}.bin"
            report[suffix] = {"fuente": pngName, "tipo": kind, "elementos": count, "bytes": len(data)}
        else:
            data, paletteBytes, count, colors = convertSprites(im, extras)
            dataName = f"sprites_{suffix}.bin"
            writePalette(outDir, suffix, paletteBytes, basArrays)
            report[suffix] = {"fuente": pngName, "tipo": kind, "elementos": count,
                              "bytes": len(data), "colores": [list(to8bit(c)) for c in colors]}
        (outDir / dataName).write_bytes(data)
        print(f"  {pngName}: {count} {'tiles' if kind == 'tiles' else 'sprites'} -> {dataName} ({len(data)} bytes)")
    # patrones de sprites que sube el juego a la memoria de patrones (los de la hoja mas grande)
    patterns = max([r["elementos"] for r in report.values() if r["tipo"] == "sprites"], default=0)
    basArrays.append(f"#define NEXT_SPRITE_PATTERNS {patterns}")
    (outDir / "palette_t1.bin").unlink(missing_ok=True)   # de versiones con paleta propia para T1
    if tilePalette:
        keys = [key for key, _ in sorted(tilePalette.items(), key=lambda item: item[1])]
        paletteBytes = b"".join(encode9bit(c, p) for c, p, _f in keys).ljust(PALETTE_TILES * 2, b"\0")
        writePalette(outDir, "t0", paletteBytes, basArrays)
        # entradas de los tiles (mapColor las tine y mapDraw las restaura desde nextPal_t0)
        basArrays.append(f"#define NEXT_TILE_COLORS {len(keys)}")
        report["paleta_tiles"] = [list(to8bit(c)) for c, _p, _f in keys]
        report["prioridad_tiles"] = [i for i, (_c, p, _f) in enumerate(keys) if p]
        # parpadeo: por entrada, su indice y sus dos colores (normal y el del otro), con su prioridad
        flashEntries = [(i, c, p, f) for i, (c, p, f) in enumerate(keys) if f is not None]
        report["parpadeo_tiles"] = [i for i, _c, _p, _f in flashEntries]
        if flashEntries:
            values = []
            for i, c, p, f in flashEntries:
                values += [i, *encode9bit(c, p), *encode9bit(f, p)]
            basArrays.append(f"#define NEXT_FLASH_COUNT {len(flashEntries)}")
            basArrays.append("' indice de paleta, color normal (2 bytes) y color parpadeando (2 bytes)")
            basArrays.append(f"Dim nextFlash({len(values) - 1}) As Ubyte => {{{', '.join(str(v) for v in values)}}}")
    (outDir / "next_graficos.json").write_text(json.dumps(report, indent=4), encoding="utf-8")
    (outDir / "nextgfx.bas").write_text("\n".join(basArrays) + "\n", encoding="utf-8")
    return report


def writePalette(outDir, suffix, paletteBytes, basArrays):
    """Escribe palette_<suffix>.bin y anade su array nextPal_<suffix> a nextgfx.bas."""
    (outDir / f"palette_{suffix}.bin").write_bytes(paletteBytes)
    basArrays.append(f"Dim nextPal_{suffix}({len(paletteBytes) - 1}) As Ubyte => "
                     f"{{{', '.join(str(b) for b in paletteBytes)}}}")


def decodeTiles(bank, paletteBytes, count, cols=16):
    """Imagen de los tiles de un banco (para comprobar la conversion)."""
    rows = -(-count // cols)
    out = Image.new("RGB", (cols * TILE_SIZE, rows * TILE_SIZE))
    palette = [decode9bit(paletteBytes[2 * i], paletteBytes[2 * i + 1]) for i in range(PALETTE_TILES)]
    for tile in range(count):
        x0, y0 = (tile % cols) * TILE_SIZE, (tile // cols) * TILE_SIZE
        for y in range(TILE_SIZE):
            for x in range(TILE_SIZE):
                out.putpixel((x0 + x, y0 + y), to8bit(palette[bank[tile * TILE_BYTES + y * TILE_SIZE + x]]))
    return out


def decodeSprites(data, paletteBytes, count):
    """Imagen RGBA de los sprites de una hoja (para comprobar la conversion)."""
    cols = 16 if count > 16 else max(count, 1)
    rows = -(-count // cols)
    out = Image.new("RGBA", (cols * SPRITE_SIZE, rows * SPRITE_SIZE), (0, 0, 0, 0))
    palette = [decode9bit(paletteBytes[2 * i], paletteBytes[2 * i + 1]) for i in range(PALETTE_SPRITES)]
    for sprite in range(count):
        x0, y0 = (sprite % cols) * SPRITE_SIZE, (sprite // cols) * SPRITE_SIZE
        for y in range(SPRITE_SIZE):
            for x in range(0, SPRITE_SIZE, 2):
                byte = data[sprite * SPRITE_BYTES + y * (SPRITE_SIZE // 2) + x // 2]
                for dx, index in ((0, byte >> 4), (1, byte & 15)):
                    if index == 0:
                        continue
                    out.putpixel((x0 + x + dx, y0 + y), to8bit(palette[index]) + (255,))
    return out


def main(argv):
    if len(argv) != 3:
        print("Uso: python -m builder.NextGraphics <carpeta assets/map> <carpeta salida>")
        return 2
    print("Conversion de graficos de Next:")
    convertProject(argv[1], argv[2])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
