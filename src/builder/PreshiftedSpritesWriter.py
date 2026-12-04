class PreshiftedSpritesWriter:
    @staticmethod
    def write(preshiftedSprites, outputFile):
        if not preshiftedSprites or not isinstance(preshiftedSprites, list):
            raise TypeError("preshiftedSprites must be a non-empty list.")

        with open(outputFile, "w") as f:
            f.write("'REM --SPRITE SECTION--\n\n")
            f.write("asm\n\n")

            # Write SPRITE_BUFFER
            f.write("SPRITE_BUFFER:\n")
            for sprite_index, sprite in enumerate(preshiftedSprites):
                f.write(f"S{sprite_index:02}_ADDRESS:\n")  # Add sprite label

                for i in range(0, len(sprite.pixels), 8):  # Write 8 bytes per line
                    f.write("    DEFB " + ", ".join(f"{byte:03X}h" for byte in sprite.pixels[i:i+8]) + "\n")
                if sprite_index < len(preshiftedSprites) - 1:  # Add a blank line between preshiftedSprites
                    f.write("\n")

            # Write SPRITE_INDEX
            f.write("\nSPRITE_INDEX:\n")
            sprite_offset = 0
            for sprite in preshiftedSprites:
                sprite_size = len(sprite.pixels)  # Calculate the size of the sprite in bytes
                f.write(f"    DEFW (SPRITE_BUFFER + {sprite_offset})\n")
                sprite_offset += sprite_size  # Increment the offset by the size of the current sprite

            # Write SPRITE_COUNT
            f.write("\nSPRITE_COUNT:\n")
            f.write(f"    DEFB {len(preshiftedSprites)}\n")  # Total number of preshiftedSprites

            f.write("\nend asm\n")

    @staticmethod
    def bankedData(preshiftedSprites, masks=None):
        """Datos de los sprites tal y como van en el banco (cada sprite seguido de su mascara)
        y el offset de cada uno."""
        if not preshiftedSprites or not isinstance(preshiftedSprites, list):
            raise TypeError("preshiftedSprites must be a non-empty list.")
        if masks is not None and len(masks) != len(preshiftedSprites):
            raise ValueError("masks must have one entry per sprite.")

        data = bytearray()
        offsets = []
        for idx, sprite in enumerate(preshiftedSprites):
            offsets.append(len(data))
            data.extend(sprite.pixels)
            if masks is not None:
                if len(masks[idx].pixels) != len(sprite.pixels):
                    raise ValueError("mask size differs from sprite size.")
                data.extend(masks[idx].pixels)
        return data, offsets

    @staticmethod
    def writeBanked(preshiftedSprites, outputFile, binFile, baseAddress="SPRITES_BANK_ADDRESS", masks=None):
        """Sprites en banco de memoria: los datos van a un binario que se carga en
        baseAddress dentro del banco de sprites, y el .zxbas solo contiene el índice
        (que se queda en memoria principal). Por defecto baseAddress es el #DEFINE
        SPRITES_BANK_ADDRESS que escribe ConfigWriter en config.bas.
        Si se pasan mascaras (ENABLE_SPRITE_MASKS), cada sprite va seguido de la
        suya, con el mismo tamano y formato; el indice apunta a los graficos."""
        data, offsets = PreshiftedSpritesWriter.bankedData(preshiftedSprites, masks)

        with open(binFile, "wb") as f:
            f.write(data)

        with open(outputFile, "w") as f:
            f.write("'REM --SPRITE SECTION (BANKED)--\n\n")
            f.write("asm\n\n")
            f.write(f"SPRITE_BUFFER EQU {baseAddress}\n")
            f.write(f"SPRITE_BUFFER_BANKED_SIZE EQU {len(data)}\n")

            f.write("\nSPRITE_INDEX:\n")
            for offset in offsets:
                f.write(f"    DEFW (SPRITE_BUFFER + {offset})\n")

            f.write("\nSPRITE_COUNT:\n")
            f.write(f"    DEFB {len(preshiftedSprites)}\n")

            f.write("\nend asm\n")

        return len(data)