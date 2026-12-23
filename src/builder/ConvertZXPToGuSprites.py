from pathlib import Path
from builder import helper
from builder.GenerateUnshiftedData import GenerateUnshiftedData
from builder.Charset import CharSet
from builder.ZXPToSpritesConversor import ZXPToSpritesConversor
from builder.PreshiftedSpritesWriter import PreshiftedSpritesWriter
from builder.SpriteMaskGenerator import SpriteMaskGenerator

# mirilla por defecto (crosshair.zxp): apuntando y disparando
DEFAULT_CROSSHAIR = """ZX-Paintbrush image

0001100010011001
0011110001011010
0100001000100100
1101101111000011
1101101111000011
0100001000100100
0011110001011010
0001100010011001

47 47
"""


class ConvertZXPToGuSprites:
    @staticmethod
    def unshiftSprites(sprites):
        unshiftedSprites = []
        for sprite in sprites:
            charset = CharSet.createFromSprite(sprite.data, sprite.width // 8, sprite.height // 8)
            unshiftedSprites.append(GenerateUnshiftedData.generate(charset))
        
        return unshiftedSprites
    
    @staticmethod
    def loadSprites(zxpName):
        """Sprites de una hoja .zxp del mapa mas las balas (siempre al final)."""
        sprites = ZXPToSpritesConversor.convert(str(Path(helper.MAP_FOLDER, zxpName)))
        sprites.extend(ConvertZXPToGuSprites.extraSprites())

        # GuSprites calcula la entrada del indice de sprites con 8 bits
        from builder.SpriteSheet import MAX_SPRITES
        if len(sprites) > MAX_SPRITES:
            raise ValueError(f"Demasiados sprites: {len(sprites)} (sprites + balas); el maximo es {MAX_SPRITES}")
        return sprites

    @staticmethod
    def extraSprites():
        """Sprites de 8x8 que van detras de la hoja, en el orden de sus IDs (definitions.bas). Tambien
        los usa Next (NextGraphics) para los patrones de hardware que siguen a sprites.png."""
        sprites = []
        # balas del protagonista: 2 (bullet.zxp, con animacion o boomerang) o 4 (bulletOverhead.zxp)
        bulletFile = str(Path(helper.MAP_FOLDER, "bulletOverhead.zxp"))
        bulletCount = 4
        if helper.getBulletAnimation() == True or helper.getBoomerangEnabled() == True:
            bulletCount = 2
            bulletFile = str(Path(helper.MAP_FOLDER, "bullet.zxp"))
        if helper.getCrosshairEnabled():
            # mirilla: sus 2 sprites en lugar de los de la bala
            sprites.extend(ConvertZXPToGuSprites.crosshairSprites())
        else:
            sprites.extend(ConvertZXPToGuSprites.withPng(ZXPToSpritesConversor.convert(bulletFile, bulletCount, 8, 8), bulletFile))

        # bala enemiga: 2 frames de enemyBullet.zxp (alternan al moverse)
        if helper.getEnemiesShoot() > 0:
            sprites.extend(ConvertZXPToGuSprites.enemyBulletSprites(bulletFile, bulletCount))

        # espada: 4 sprites de sword.zxp (derecha, izquierda, arriba y abajo), detras de las balas enemigas
        if helper.getSwordEnabled():
            sprites.extend(ConvertZXPToGuSprites.swordSprites())
        return sprites

    @staticmethod
    def withPng(sprites, zxpFile, frames=None):
        """Marca cada sprite con su PNG (el del .zxp) y su numero de fotograma: Next lo pinta con los
        colores del PNG si existe (NextGraphics); el 128K solo usa los bits del .zxp."""
        png = str(Path(zxpFile).with_suffix(".png"))
        for i, sprite in enumerate(sprites):
            sprite.png = (png, frames[i] if frames else i)
        return sprites

    @staticmethod
    def crosshairSprites():
        """Los 2 sprites de la mirilla (crosshair.zxp): apuntando y disparando. Si el proyecto no lo tiene,
        se crea con una mirilla por defecto para poder editarla."""
        crosshairFile = Path(helper.MAP_FOLDER, "crosshair.zxp")
        if not crosshairFile.is_file():
            print("crosshair.zxp not found: created with a default crosshair")
            crosshairFile.write_text(DEFAULT_CROSSHAIR)
        if ConvertZXPToGuSprites.frames8x8(str(crosshairFile)) < 2:
            raise ValueError("crosshair.zxp necesita 2 sprites de 8x8 (apuntando y disparando)")
        return ConvertZXPToGuSprites.withPng(ZXPToSpritesConversor.convert(str(crosshairFile), 2, 8, 8), crosshairFile)

    @staticmethod
    def swordSprites():
        """Los 4 sprites de la espada (sword.zxp). Si el proyecto no lo tiene, los de bulletOverhead.zxp."""
        swordFile = Path(helper.MAP_FOLDER, "sword.zxp")
        if not swordFile.is_file():
            print("WARNING: sword.zxp not found: using the sprites of bulletOverhead.zxp for the sword")
            swordFile = Path(helper.MAP_FOLDER, "bulletOverhead.zxp")
        if ConvertZXPToGuSprites.frames8x8(str(swordFile)) < 4:
            raise ValueError(swordFile.name + " necesita 4 sprites de 8x8 para la espada (derecha, izquierda, arriba y abajo)")
        return ConvertZXPToGuSprites.withPng(ZXPToSpritesConversor.convert(str(swordFile), 4, 8, 8), swordFile)

    @staticmethod
    def enemyBulletSprites(bulletFile, bulletCount):
        """Los 2 frames de la bala enemiga. Los proyectos antiguos sin enemyBullet.zxp la tenian detras de
        las balas del protagonista (un solo frame): se usa ese dos veces."""
        enemyFile = Path(helper.MAP_FOLDER, "enemyBullet.zxp")
        if enemyFile.is_file():
            available = ConvertZXPToGuSprites.frames8x8(str(enemyFile))
            if available == 0:
                raise ValueError("enemyBullet.zxp no tiene ningun sprite de 8x8")
            frames = ZXPToSpritesConversor.convert(str(enemyFile), min(2, available), 8, 8)
            ConvertZXPToGuSprites.withPng(frames, enemyFile)
            return (frames * 2)[:2]      # con un solo frame, se repite
        print("WARNING: enemyBullet.zxp not found: using the enemy bullet of " + Path(bulletFile).name)
        available = ConvertZXPToGuSprites.frames8x8(bulletFile)
        if available <= bulletCount:
            raise ValueError("Falta enemyBullet.zxp (2 sprites de 8x8 para la bala enemiga)")
        frame = ZXPToSpritesConversor.convert(bulletFile, bulletCount + 1, 8, 8)[-1]
        ConvertZXPToGuSprites.withPng([frame], bulletFile, [bulletCount])
        return [frame, frame]

    @staticmethod
    def frames8x8(zxpFile):
        """Sprites de 8x8 que hay en la primera fila de un .zxp (ancho de las lineas de bits / 8)."""
        with open(zxpFile, "r") as f:
            widths = [len(l.strip()) for l in f if l.strip() and set(l.strip()) <= {"0", "1"}]
        return widths[0] // 8 if widths else 0

    @staticmethod
    def masksFor(sprites):
        """Mascaras automaticas (silueta + contorno), mismo formato que los graficos, o None."""
        if not helper.getSpriteMasks():
            return None
        maskSprites = [SpriteMaskGenerator.generate(sprite, outline=True) for sprite in sprites]
        return ConvertZXPToGuSprites.unshiftSprites(maskSprites)

    @staticmethod
    def appendAltSprites(sprites_bin, mainSize):
        """Segundo juego de sprites (sprites_alt.zxp) detras del principal en el banco. Tiene que
        ocupar lo mismo: el sprite N alternativo esta en la direccion del N + mainSize
        (SPRITE_BUFFER_BANKED_SIZE), que es lo que suma GuSprites cuando spritesAlt = 1
        (lo ponen swapScreen y el switcher segun spritesAlternativeMode)."""
        altFile = Path(helper.MAP_FOLDER, "sprites_alt.zxp")
        if not altFile.is_file():
            raise ValueError("Se usan los sprites alternativos (spritesAlternativeMode) pero no existe " + str(altFile))
        sprites = ConvertZXPToGuSprites.loadSprites("sprites_alt.zxp")
        graphics = ConvertZXPToGuSprites.unshiftSprites(sprites)
        data, _offsets = PreshiftedSpritesWriter.bankedData(graphics, ConvertZXPToGuSprites.masksFor(sprites))
        if len(data) != mainSize:
            raise ValueError("sprites_alt.zxp tiene que ocupar lo mismo que sprites.zxp (" + str(len(data)) + " bytes frente a " + str(mainSize) + ")")
        if mainSize + len(data) > helper.MEMORY_BANK_SIZE:
            raise ValueError("Los dos juegos de sprites no caben en el banco de sprites: " + str(mainSize + len(data)) + " bytes de " + str(helper.MEMORY_BANK_SIZE))
        with open(sprites_bin, "ab") as f:
            f.write(data)

    @staticmethod
    def convert():
        sprites = ConvertZXPToGuSprites.loadSprites("sprites.zxp")

        # Los sprites se guardan siempre sin prerrotar (STORE_UNSHIFTED_SPRITES, lo pone tiled-build.py).
        # Los datos van al banco de sprites (ver spritesBank en definitions.bas) y sprites.bas
        # solo lleva el indice.
        sprites_bin = helper.OUTPUT_FOLDER + "sprites.bin"
        unshiftedSprites = ConvertZXPToGuSprites.unshiftSprites(sprites)
        mainSize = PreshiftedSpritesWriter.writeBanked(unshiftedSprites, "targets/zx128/boriel/lib/sprites.bas", sprites_bin, masks=ConvertZXPToGuSprites.masksFor(sprites))

        if helper.getSpritesAlt():
            ConvertZXPToGuSprites.appendAltSprites(sprites_bin, mainSize)

    @staticmethod
    def writeSimple(sprites):
        if not sprites or not isinstance(sprites, list):
            raise TypeError("sprites must be a non-empty list.")

        with open('targets/zx128/boriel/lib/sprites.bas', "w") as f:
            f.write("'REM --SPRITE SECTION--\n\n")
            f.write("asm\n\n")
            f.write("SPRITE_BUFFER:\n")
            
            charsetOffsets = [0]
            for spriteIdx, sprite in enumerate(sprites):
                charset = CharSet.createFromSprite(sprite.data, sprite.width // 8, sprite.height // 8)
                
                f.write("\tDEFB ")
                for idx, spriteData in enumerate(charset.Data):
                    if idx > 0:
                        f.write(',')
                    f.write(str(spriteData).replace("[", "").replace("]", ""))
                
                charsetOffsets.append(charsetOffsets[spriteIdx] + (len(charset.Data)*8))
                f.write('\n')
            
            f.write("SPRITE_INDEX:\n")
            
            for idx, sprite in enumerate(sprites):
                f.write("\tDEFW (SPRITE_BUFFER + " + str(charsetOffsets[idx]) + ")\n")
            
            f.write("SPRITE_COUNT:\n")
            f.write("\tDEFB " + str(len(sprites)) + "\n")

            f.write("end asm\n")
            
            f.write("\n")

    @staticmethod
    def writeGuSpritesBinary(sprites, filename_16="targets/zx128/boriel/lib/gusprites_16.bin", filename_8="targets/zx128/boriel/lib/gusprites_8.bin"):
        sprites_16 = bytearray()
        sprites_8 = bytearray()
        
        for sprite in sprites:
            charset = CharSet.createFromSprite(sprite.data, sprite.width // 8, sprite.height // 8)
            
            flat_data = [byte for block in charset.Data for byte in block]
            
            if sprite.width == 16 and sprite.height == 16:
                sprites_16.extend(flat_data)
            elif sprite.width == 8 and sprite.height == 8:
                sprites_8.extend(flat_data)
                
        with open(filename_16, 'wb') as f:
            f.write(sprites_16)
            
        with open(filename_8, 'wb') as f:
            f.write(sprites_8)