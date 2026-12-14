# -*- coding: utf-8 -*-
"""Referencia de los atributos del juego (docs/referencia-atributos.md), generada del catalogo de MapProperties.py:
una tabla por categoria con el nombre, los valores posibles, el valor por defecto y la descripcion.

El visor de la documentacion (DocsView) la genera al vuelo, asi que en el launcher siempre esta al dia.
El fichero de docs/ (el que se ve en GitHub) se regenera desde src/ con:  python -m builder.AttributesReference
"""
from configuration.project import DEFAULT_PROJECT, PROJECTS_FOLDER, ROOT_FOLDER
from builder.MapProperties import CATEGORY_PLATFORMS, COLOR_PROPERTIES, EDITOR_ENUMS, MAP_PROPERTY_CATEGORIES, readEnums

REFERENCE_PAGE = "referencia-atributos.md"
REFERENCE_FILE = ROOT_FOLDER / "docs" / REFERENCE_PAGE
PLATFORM_NAMES = {"zx128": "ZX Spectrum 128K", "next": "ZX Spectrum Next"}
COLOR_KINDS = {"color": "color (0-7)", "attr": "atributo de color", "attr0": "atributo de color (0 = sin color)",
               "attrNoFlash": "atributo de color", "paperNoFlash": "papel y brillo"}


def cell(text):
    """Texto para una celda de tabla de Markdown."""
    return str(text).replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;").replace("\n", " ")


def valuesText(name, kind, enums):
    if name in COLOR_PROPERTIES:
        return COLOR_KINDS.get(COLOR_PROPERTIES[name], "color")
    if kind == "bool":
        return "sí / no"
    if kind == "int":
        return "número"
    if kind == "str":
        return "texto"
    if kind.startswith("enum:"):
        enum = kind[5:]
        if enum in EDITOR_ENUMS:
            return "idiomas del proyecto"
        return ", ".join(f"`{value}`" for value in enums.get(enum, [])) or enum
    return kind


def defaultText(kind, default):
    if kind == "bool":
        return "sí" if default else "no"
    if default == "" or default is None:
        return "(vacío)"
    return f"`{default}`"


def referenceMarkdown():
    enums = readEnums(PROJECTS_FOLDER / DEFAULT_PROJECT / "assets" / "map" / "maps.tiled-project")
    lines = ["# Referencia de atributos", "",
             "Todos los atributos del juego (Juego → Atributos del Juego), por categorías, con sus valores posibles "
             "y el valor que se usa si no se cambia. Las explicaciones con ejemplos e imágenes están en el resto de "
             "la documentación.", "",
             "*Esta página se genera a partir del motor: no la edites a mano.*", ""]
    for key, titleEs, _titleEn, props in MAP_PROPERTY_CATEGORIES:
        lines += [f"## {titleEs}", ""]
        platforms = CATEGORY_PLATFORMS.get(key)
        if platforms:
            lines += ["Sólo en " + " y ".join(PLATFORM_NAMES.get(p, p) for p in platforms) + ".", ""]
        lines += ["| Atributo | Valores | Por defecto | Descripción |", "|---|---|---|---|"]
        for name, kind, default, descriptionEs, _descriptionEn in props:
            lines.append(f"| **{name}** | {cell(valuesText(name, kind, enums))} | {cell(defaultText(kind, default))} "
                         f"| {cell(descriptionEs)} |")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    REFERENCE_FILE.write_text(referenceMarkdown(), encoding="utf-8")
    print(f"Generada {REFERENCE_FILE}")
