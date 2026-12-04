import os
import re
import shutil

# Idiomas del juego de un proyecto: un fichero projects/<nombre>/langs/texts_<codigo>.bas
# por idioma. El atributo gameLanguage elige cual se compila.
LANG_FILE = re.compile(r"^texts_([a-z][a-z0-9_]*)\.bas$")
VALID_CODE = re.compile(r"^[a-z][a-z0-9_]{1,7}$")


def languageFile(folder, code):
    return os.path.join(folder, "texts_" + code + ".bas")


def listLanguages(folder):
    """Codigos de idioma del proyecto (es y en primero, el resto en orden alfabetico)."""
    if not os.path.isdir(folder):
        return []
    codes = sorted(m.group(1) for m in (LANG_FILE.match(f) for f in os.listdir(folder)) if m)
    first = [c for c in ("es", "en") if c in codes]
    return first + [c for c in codes if c not in first]


def isValidLanguageCode(code):
    return bool(VALID_CODE.match(code or ""))


def createLanguage(folder, code, base):
    """Crea texts_<code>.bas copiando el idioma base, para traducirlo despues."""
    if not isValidLanguageCode(code):
        raise ValueError("invalid")
    target = languageFile(folder, code)
    if os.path.exists(target):
        raise FileExistsError(target)
    shutil.copyfile(languageFile(folder, base), target)
    return target
