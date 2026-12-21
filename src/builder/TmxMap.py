# -*- coding: utf-8 -*-
"""Modelo de maps.tmx (Tiled, mapa infinito por chunks) para el editor de mapa. Sin Qt.

Cada chunk de la capa de tiles es una pantalla. Los objetos (sprites, enemigos, textos, puntos de
recorrido y atributos de pantalla) van en los objectgroup con coordenadas en pixeles del mapa.

El XML se escribe igual que lo deja Tiled: si no se toca nada, guardar produce el mismo fichero.
"""
import copy
import os
import re
import xml.etree.ElementTree as ET

TILE = 8                      # tamano de un tile del mapa en pixeles
FLIP_MASK = 0x1FFFFFFF        # bits de volteo de Tiled dentro del gid
# Fondo vacio del juego: el gid 0 no es un tile valido para el build (gid - 1), y Tiled descarta
# los chunks que son todo ceros, asi que una pantalla vacia se borraria al abrir el mapa.
EMPTY_TILE = 1
SCREEN_ATTRIBUTES = "screen_attributes"


class TmxError(Exception):
    pass


class Tileset:
    def __init__(self, el):
        self.name = el.get("name")
        self.firstgid = int(el.get("firstgid"))
        self.tilecount = int(el.get("tilecount"))
        self.columns = int(el.get("columns"))
        self.tileWidth = int(el.get("tilewidth"))
        self.tileHeight = int(el.get("tileheight"))
        self.image = el.find("image").get("source")

    def contains(self, gid):
        return self.firstgid <= gid < self.firstgid + self.tilecount

    def index(self, gid):
        return gid - self.firstgid


class TmxMap:
    def __init__(self, path):
        self.path = path
        self.folder = os.path.dirname(os.path.abspath(path))
        self.dirty = False
        self._undo = []
        self._load()

    # ------------------------------------------------------------------ carga y undo

    def _load(self):
        self.tree = ET.parse(self.path)
        self.root = self.tree.getroot()
        self.tilesets = [Tileset(e) for e in self.root.findall("tileset")]
        self.layer = self.root.find("layer")
        if self.layer is None:
            raise TmxError("maps.tmx no tiene capa de tiles")
        self.chunkEls = {}
        for c in self.layer.findall("data/chunk"):
            self.chunkEls[(int(c.get("x")), int(c.get("y")))] = c
        self.groups = self.root.findall("objectgroup")
        if not self.groups:
            raise TmxError("maps.tmx no tiene objectgroup")
        self._tiles = {}
        self._changedChunks = set()

    def mapProperty(self, name, default=None):
        """Valor de una propiedad del mapa (propiedades globales de maps.tmx), o default."""
        for p in self.root.findall("properties/property"):
            if p.get("name") == name:
                value = p.get("value", default)
                try:
                    return int(value)
                except (TypeError, ValueError):
                    return value
        return default

    def chunkKeys(self):
        """Pantallas ordenadas por fila y columna."""
        return sorted(self.chunkEls, key=lambda k: (k[1], k[0]))

    def chunkSize(self, key):
        c = self.chunkEls[key]
        return int(c.get("width")), int(c.get("height"))

    def snapshot(self):
        """Estado completo del mapa (para deshacer)."""
        return self._serialize()

    def pushUndo(self):
        self._undo.append(self._serialize())
        if len(self._undo) > 200:
            del self._undo[0]

    def canUndo(self):
        return bool(self._undo)

    def discardUndo(self):
        """Quita el ultimo punto de deshacer (un gesto que al final no cambio nada)."""
        if self._undo:
            self._undo.pop()

    def undo(self):
        if not self._undo:
            return False
        data = self._undo.pop()
        self.root = ET.fromstring(data)
        self.tree = ET.ElementTree(self.root)
        self._reindex()
        self.dirty = True
        return True

    def _reindex(self):
        self.tilesets = [Tileset(e) for e in self.root.findall("tileset")]
        self.layer = self.root.find("layer")
        self.chunkEls = {}
        for c in self.layer.findall("data/chunk"):
            self.chunkEls[(int(c.get("x")), int(c.get("y")))] = c
        self.groups = self.root.findall("objectgroup")
        self._tiles = {}
        self._changedChunks = set(self.chunkEls)

    # ------------------------------------------------------------------ rejilla de pantallas

    def grid(self):
        """Columnas (x en pixeles de tile) y filas (y) de la rejilla de pantallas, ordenadas."""
        xs = sorted({k[0] for k in self.chunkEls})
        ys = sorted({k[1] for k in self.chunkEls})
        return xs, ys

    def isGridFull(self):
        xs, ys = self.grid()
        return len(self.chunkEls) == len(xs) * len(ys)

    def edgeKeys(self, axis):
        xs, ys = self.grid()
        if axis == "row":
            return [k for k in self.chunkEls if k[1] == max(ys)]
        return [k for k in self.chunkEls if k[0] == max(xs)]

    def _addChunks(self, keys):
        w, h = self.chunkSize(self.chunkKeys()[0])
        data = self.layer.find("data")
        for key in keys:
            self.chunkEls[key] = ET.SubElement(data, "chunk", {"x": str(key[0]), "y": str(key[1]),
                                                                "width": str(w), "height": str(h)})
            self._tiles[key] = [EMPTY_TILE] * (w * h)
            self._changedChunks.add(key)
        # Tiled guarda los chunks ordenados por fila y columna
        children = list(data)
        for child in children:
            data.remove(child)
        for child in sorted(children, key=lambda c: (int(c.get("y")), int(c.get("x")))):
            data.append(child)
        self.dirty = True

    def addRow(self):
        """Anade una fila debajo de la ultima. Devuelve las pantallas nuevas."""
        xs, ys = self.grid()
        h = self.chunkSize(self.chunkKeys()[0])[1]
        keys = [(x, max(ys) + h) for x in xs]
        self._addChunks(keys)
        return keys

    def addColumn(self):
        """Anade una columna a la derecha de la ultima. Devuelve las pantallas nuevas."""
        xs, ys = self.grid()
        w = self.chunkSize(self.chunkKeys()[0])[0]
        keys = [(max(xs) + w, y) for y in ys]
        self._addChunks(keys)
        return keys

    def removalProblems(self, axis):
        """Motivos por los que no se puede quitar la ultima fila o columna (lista vacia si se puede)."""
        keys = self.edgeKeys(axis)
        order = self.chunkKeys()
        gone = {order.index(k) for k in keys}
        removedObjs = [obj for key in keys for _, obj in self.objectsIn(key)]
        removedIds = {obj.get("id") for obj in removedObjs}
        problems = []
        if any(obj.get("type") == "player" for obj in removedObjs):
            problems.append("player")
        for group in self.groups:
            for obj in group.findall("object"):
                if obj in removedObjs:
                    continue
                for prop in obj.findall("properties/property"):
                    if prop.get("name") == "teleportTo" and prop.get("value", "").lstrip("-").isdigit() \
                            and int(prop.get("value")) in gone:
                        problems.append("teleport")
                    if prop.get("name") == "enemy" and prop.get("value") in removedIds:
                        problems.append("enemy")
        return sorted(set(problems))

    def removeEdge(self, axis):
        """Quita la ultima fila o columna con sus tiles y objetos. Devuelve (pantallas, objetos) quitados."""
        keys = self.edgeKeys(axis)
        objs = [obj for key in keys for _, obj in self.objectsIn(key)]
        for obj in objs:
            self.removeObject(obj)
        data = self.layer.find("data")
        for key in keys:
            data.remove(self.chunkEls.pop(key))
            self._tiles.pop(key, None)
            self._changedChunks.discard(key)
        self.dirty = True
        return len(keys), len(objs)

    def remapTeleports(self, oldCols, newCols):
        """Los teleportTo son indices de pantalla (fila * columnas + columna): al cambiar el numero
        de columnas hay que recalcularlos. Un indice que ya no cabe se deja sin tocar."""
        for group in self.groups:
            for prop in group.findall("object/properties/property"):
                if prop.get("name") != "teleportTo" or not prop.get("value", "").lstrip("-").isdigit():
                    continue
                value = int(prop.get("value"))
                row, col = divmod(value, oldCols)
                if col < newCols:
                    prop.set("value", str(row * newCols + col))
                    self.dirty = True

    # ------------------------------------------------------------------ tiles

    def tiles(self, key):
        """Lista plana de gids de la pantalla (fila a fila)."""
        if key not in self._tiles:
            text = self.chunkEls[key].text or ""
            values = [int(v) for v in re.split(r"[,\s]+", text.strip()) if v != ""]
            w, h = self.chunkSize(key)
            if len(values) != w * h:
                raise TmxError("Pantalla %s con %d tiles, se esperaban %d" % (key, len(values), w * h))
            self._tiles[key] = values
        return self._tiles[key]

    def getTile(self, key, col, row):
        w, _ = self.chunkSize(key)
        return self.tiles(key)[row * w + col]

    def setTile(self, key, col, row, gid):
        w, _ = self.chunkSize(key)
        values = self.tiles(key)
        if values[row * w + col] == gid:
            return False
        values[row * w + col] = gid
        self._changedChunks.add(key)
        self.dirty = True
        return True

    def _chunkText(self, key):
        w, h = self.chunkSize(key)
        values = self.tiles(key)
        rows = [",".join(str(v) for v in values[r * w:(r + 1) * w]) for r in range(h)]
        return "\n" + "\n".join(row + ("," if r < h - 1 else "") for r, row in enumerate(rows)) + "\n"

    # ------------------------------------------------------------------ tilesets y gids

    def tilesetOf(self, gid):
        gid &= FLIP_MASK
        for ts in self.tilesets:
            if ts.contains(gid):
                return ts
        return None

    # ------------------------------------------------------------------ objetos

    def objectsIn(self, key):
        """Objetos (elementos XML) cuya posicion cae dentro de la pantalla, con su objectgroup."""
        w, h = self.chunkSize(key)
        x0, y0 = key[0] * TILE, key[1] * TILE
        x1, y1 = x0 + w * TILE, y0 + h * TILE
        found = []
        for group in self.groups:
            for obj in group.findall("object"):
                x = float(obj.get("x", "0"))
                y = float(obj.get("y", "0"))
                if x0 <= x < x1 and y0 <= y < y1:
                    found.append((group, obj))
        return found

    def objectById(self, objId):
        """Objeto con ese id (las propiedades 'enemy' apuntan al id del enemigo), o None."""
        if objId is None:
            return None
        for group in self.groups:
            for obj in group.findall("object"):
                if obj.get("id") == str(objId):
                    return obj
        return None

    def screenAttributes(self, key):
        """Objeto de atributos de la pantalla o None."""
        for _, obj in self.objectsIn(key):
            if obj.get("type") == SCREEN_ATTRIBUTES:
                return obj
        return None

    def ensureScreenAttributes(self, key):
        obj = self.screenAttributes(key)
        if obj is None:
            group = self.groups[0]
            w, h = self.chunkSize(key)     # en el centro de la pantalla
            obj = self._newObject(group, key[0] * TILE + w * TILE // 2, key[1] * TILE + h * TILE // 2,
                                  type=SCREEN_ATTRIBUTES)
            ET.SubElement(obj, "point")
            self.dirty = True
        return obj

    def _newId(self):
        nextId = int(self.root.get("nextobjectid", "1"))
        self.root.set("nextobjectid", str(nextId + 1))
        return nextId

    def _newObject(self, group, x, y, name=None, type=None, gid=None, width=None, height=None):
        obj = ET.Element("object", {"id": str(self._newId())})
        if name:
            obj.set("name", name)
        if type:
            obj.set("type", type)
        if gid is not None:
            obj.set("gid", str(gid))
        obj.set("x", str(x))
        obj.set("y", str(y))
        if width is not None:
            obj.set("width", str(width))
            obj.set("height", str(height))
        group.append(obj)
        return obj

    def addSprite(self, key, gid, x, y):
        """Pone un sprite (gid de sprites o sprites alt) en pixeles del mapa."""
        group = self.groups[0]
        ts = self.tilesetOf(gid)
        width, height = (ts.tileWidth, ts.tileHeight) if ts else (16, 16)
        obj = self._newObject(group, x, y, gid=gid, width=width, height=height)
        self.dirty = True
        return obj

    def textAt(self, key, ax, ay):
        """Objeto texto de la celda (ax, ay) en tiles del mapa, o None."""
        for _, obj in self.objectsIn(key):
            if obj.get("type") == "text" and int(float(obj.get("x", "0"))) // TILE == ax \
                    and int(float(obj.get("y", "0"))) // TILE == ay:
                return obj
        return None

    def observedProperties(self):
        """Propiedades que ya usa el mapa, por categoria del catalogo: {categoria: {nombre: tipo}}."""
        from builder.PropertyCatalog import categoryOf
        observed = {}
        for group in self.groups:
            for o in group.findall("object"):
                category = categoryOf(o)
                for p in o.findall("properties/property"):
                    observed.setdefault(category, {}).setdefault(p.get("name"), p.get("type", "string"))
        return observed

    def pointsFor(self, obj):
        """Puntos (sin gid) cuya propiedad enemy apunta al id de obj."""
        objId = obj.get("id")
        out = []
        for group in self.groups:
            for o in group.findall("object"):
                if o.get("gid") is None and any(p.get("name") == "enemy" and p.get("value") == objId
                                                for p in o.findall("properties/property")):
                    out.append(o)
        return out

    def pasteSprite(self, sprite, points, x, y):
        """Pega una copia de un sprite y de sus puntos referenciados con el sprite en (x, y).
        Los puntos conservan su distancia al sprite y apuntan a la nueva copia."""
        group = self.groups[0]
        baseX, baseY = float(sprite.get("x", "0")), float(sprite.get("y", "0"))
        new = copy.deepcopy(sprite)
        new.set("id", str(self._newId()))
        new.set("x", str(int(x)))
        new.set("y", str(int(y)))
        group.append(new)
        for point in points:
            pc = copy.deepcopy(point)
            pc.set("id", str(self._newId()))
            pc.set("x", str(int(x + float(point.get("x", "0")) - baseX)))
            pc.set("y", str(int(y + float(point.get("y", "0")) - baseY)))
            for prop in pc.findall("properties/property"):
                if prop.get("name") == "enemy":
                    prop.set("value", new.get("id"))
            group.append(pc)
        self.dirty = True
        return new

    def setSpriteGid(self, obj, gid):
        """Cambia el sprite de un objeto con gid (conserva posicion, nombre y propiedades)."""
        ts = self.tilesetOf(gid)
        width, height = (ts.tileWidth, ts.tileHeight) if ts else (16, 16)
        obj.set("gid", str(gid))
        obj.set("width", str(width))
        obj.set("height", str(height))
        self.dirty = True

    def addMarker(self, key, x, y, name=None, type=None):
        """Objeto puntual (texto, punto de recorrido...) sin gid."""
        obj = self._newObject(self.groups[0], x, y, name=name, type=type)
        ET.SubElement(obj, "point")
        self.dirty = True
        return obj

    def removeObject(self, obj):
        for group in self.groups:
            if obj in list(group):
                group.remove(obj)
                self.dirty = True
                return True
        return False

    def moveObject(self, obj, x, y):
        if obj.get("x") == str(x) and obj.get("y") == str(y):
            return False
        obj.set("x", str(x))
        obj.set("y", str(y))
        self.dirty = True
        return True

    # ------------------------------------------------------------------ propiedades

    def properties(self, obj):
        """Lista de propiedades [{name, type, value, propertytype?}] del objeto (copia)."""
        container = obj.find("properties")
        if container is None:
            return []
        return [dict(p.attrib) for p in container.findall("property")]

    def setProperties(self, obj, props):
        """Reemplaza las propiedades del objeto por la lista dada (dicts con name/type/value)."""
        container = obj.find("properties")
        if container is None:
            if not props:
                return
            container = ET.Element("properties")
            obj.insert(0, container)
        for old in list(container):
            container.remove(old)
        for p in props:
            attrs = {"name": p["name"]}
            if p.get("propertytype"):
                attrs["propertytype"] = p["propertytype"]
            if p.get("type"):
                attrs["type"] = p["type"]
            attrs["value"] = p["value"]
            ET.SubElement(container, "property", attrs)
        if not len(container):
            obj.remove(container)
        self.dirty = True

    # ------------------------------------------------------------------ tipos de tile

    def _tilesetEl(self, name):
        for el in self.root.findall("tileset"):
            if el.get("name") == name:
                return el
        return None

    def tileTypes(self, name="tiles"):
        """Tipo de cada tile del tileset (id -> type) de los <tile> que lo tienen."""
        el = self._tilesetEl(name)
        types = {}
        if el is not None:
            for tile in el.findall("tile"):
                kind = tile.get("type") or tile.get("class")
                if kind:
                    types[int(tile.get("id"))] = kind
        return types

    def usedTileIds(self, names=("tiles", "dark tileset")):
        """pantalla -> conjunto de tiles (indice dentro de su tileset) de esos tilesets que usa."""
        sets = [ts for ts in self.tilesets if ts.name in names]
        used = {}
        for key in self.chunkEls:
            ids = set()
            for v in self.tiles(key):
                gid = v & FLIP_MASK
                for ts in sets:
                    if ts.contains(gid):
                        ids.add(gid - ts.firstgid)
                        break
            used[key] = ids
        return used

    def remapTiles(self, mapping, names=("tiles", "dark tileset"), numberProps=("dropTile", "finalItemTile")):
        """Cambia los tiles de esos tilesets segun mapping(indice) -> indice nuevo: los de todas las pantallas
        (con sus bits de volteo), los <tile> de los tilesets (tipos y animaciones), la propiedad "tile" de
        los atributos de pantalla y las propiedades del mapa que son un numero de tile.
        Devuelve las pantallas cambiadas."""
        sets = [ts for ts in self.tilesets if ts.name in names]
        changed = set()
        for key in self.chunkEls:
            values = self.tiles(key)
            for i, v in enumerate(values):
                gid = v & FLIP_MASK
                for ts in sets:
                    if ts.contains(gid):
                        new = ts.firstgid + mapping(gid - ts.firstgid)
                        if new != gid:
                            values[i] = new | (v & ~FLIP_MASK)
                            changed.add(key)
                        break
        self._changedChunks |= changed
        for ts in sets:
            el = self._tilesetEl(ts.name)
            tiles = el.findall("tile")
            for tile in tiles:
                tile.set("id", str(mapping(int(tile.get("id")))))
                for frame in tile.findall("animation/frame"):
                    frame.set("tileid", str(mapping(int(frame.get("tileid")))))
            if tiles:                               # ordenados por id (el export de Tiled lo necesita)
                start = list(el).index(tiles[0])
                for tile in tiles:
                    el.remove(tile)
                for i, tile in enumerate(sorted(tiles, key=lambda e: int(e.get("id")))):
                    el.insert(start + i, tile)
        for group in self.groups:
            for obj in group.findall("object"):
                if obj.get("type") != SCREEN_ATTRIBUTES:
                    continue
                for prop in obj.findall("properties/property"):
                    if prop.get("name") == "tile" and prop.get("value", "").isdigit():
                        prop.set("value", str(mapping(int(prop.get("value")))))
        for prop in self.root.findall("properties/property"):
            if prop.get("name") in numberProps and prop.get("value", "").isdigit() and int(prop.get("value")) > 0:
                prop.set("value", str(mapping(int(prop.get("value")))))
        self.dirty = True
        return changed

    def clearUndo(self):
        self._undo.clear()

    def setTileTypes(self, types, name="tiles"):
        """Cambia los tipos del tileset por los de types (id -> type). Los <tile> quedan ordenados por id
        (el export de Tiled lo necesita) y conservan lo demas que tengan (animaciones, propiedades)."""
        el = self._tilesetEl(name)
        children = list(el)
        firstPos = next((i for i, child in enumerate(children) if child.tag == "tile"), None)
        tiles = {}
        for tile in el.findall("tile"):
            el.remove(tile)
            tid = int(tile.get("id"))
            tile.attrib.pop("class", None)
            if tid in types:
                tile.set("type", types[tid])
            else:
                tile.attrib.pop("type", None)
            if len(tile.attrib) > 1 or len(tile):      # solo queda el id: sobra
                tiles[tid] = tile
        for tid, kind in types.items():
            if tid not in tiles:
                tiles[tid] = ET.Element("tile", {"id": str(tid), "type": kind})
        if firstPos is None:
            firstPos = list(el).index(el.find("image")) + 1
        for i, tid in enumerate(sorted(tiles)):
            el.insert(firstPos + i, tiles[tid])
        self.dirty = True

    # ------------------------------------------------------------------ guardar

    def _flushChunks(self):
        for key in self._changedChunks:
            self.chunkEls[key].text = self._chunkText(key)
        self._changedChunks = set()

    def _serialize(self):
        self._flushChunks()
        ET.indent(self.root, space=" ")
        body = ET.tostring(self.root, encoding="unicode")
        body = re.sub(r"\s+/>", "/>", body)
        return '<?xml version="1.0" encoding="UTF-8"?>\n' + body + "\n"

    def save(self):
        data = self._serialize()
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(data)
        os.replace(tmp, self.path)
        self.dirty = False
