from collections import deque

from builder.Sprite import Sprite


class SpriteMaskGenerator:
    """Genera la mascara de un sprite automaticamente.

    La mascara se devuelve "invertida": 1 = pixel opaco (borra el fondo),
    0 = transparente. Asi tiene el mismo formato que un sprite y se le pueden
    aplicar exactamente los mismos desplazamientos (que rellenan con ceros).

    - Silueta: todo pixel que no se puede alcanzar desde fuera del sprite
      caminando por pixeles vacios (en horizontal/vertical). Los huecos
      cerrados del dibujo quedan opacos.
    - Contorno: la silueta se ensancha 1 pixel (8 vecinos), de modo que el
      sprite queda rodeado por un borde de pixeles "apagados" que lo separa
      del fondo. Lo que se sale del tamano del sprite se pierde.
    """

    @staticmethod
    def silhouette(data, width, height):
        # Rejilla con 1 pixel de margen para empezar el relleno desde fuera
        W, H = width + 2, height + 2
        outside = [[False] * W for _ in range(H)]
        outside[0][0] = True
        queue = deque([(0, 0)])

        def empty(x, y):
            if x == 0 or y == 0 or x == W - 1 or y == H - 1:
                return True
            return data[y - 1][x - 1] == 0

        while queue:
            x, y = queue.popleft()
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < W and 0 <= ny < H and not outside[ny][nx] and empty(nx, ny):
                    outside[ny][nx] = True
                    queue.append((nx, ny))

        return [[0 if outside[y + 1][x + 1] else 1 for x in range(width)] for y in range(height)]

    @staticmethod
    def dilate(mask, width, height):
        result = [[0] * width for _ in range(height)]
        for y in range(height):
            for x in range(width):
                if mask[y][x]:
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            nx, ny = x + dx, y + dy
                            if 0 <= nx < width and 0 <= ny < height:
                                result[ny][nx] = 1
        return result

    @staticmethod
    def generate(sprite, outline=True):
        mask = SpriteMaskGenerator.silhouette(sprite.data, sprite.width, sprite.height)
        if outline:
            mask = SpriteMaskGenerator.dilate(mask, sprite.width, sprite.height)
        return Sprite(mask, sprite.width, sprite.height)
