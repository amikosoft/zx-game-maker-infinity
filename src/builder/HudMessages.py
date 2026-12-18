# -*- coding: utf-8 -*-
"""Mensajes del HUD (printMessage): los usa tiled-build al generar messages.bin y el editor de textos
para avisar de la longitud maxima."""

# mensajes del HUD (printMessage): no van en el codigo sino en el banco de textos, detras de los titulos,
# MESSAGE_LENGTH bytes cada uno (centrados con espacios) para leerlos por indice (MSG_<nombre>)
MESSAGE_LENGTH = 10  # letras por mensaje (en el banco de textos, centrados en su hueco)
HUD_MESSAGES = [
    # (indice, constante del fichero de idioma, texto si un proyecto antiguo no la tiene)
    ("PAUSE", "TEXT_PAUSE", "PAUSE"),
    ("BOSS", "TEXT_BOSS", "BOSS!!"),
    ("SHIELD_LOST", "TEXT_SHIELD_LOST", "NO SHIELD"),
    ("NEED_KEYS", "TEXT_NEED_KEYS", "NEED KEYS"),
    ("KILL_ALL", "TEXT_KILL_ALL", "KILL ALL"),
    ("ALL_ITEMS", "TEXT_ALL_ITEMS", "ALL ITEMS!"),
    ("NEW_ITEM", "TEXT_NEW_ITEM", "ITEM!!"),
    ("CHECK_POINT", "TEXT_CHECK_POINT", "CHECKED!!"),
    ("COINS", "TEXT_COINS", "COINS"),
    ("KEY_FOUND", "TEXT_KEY_FOUND", "KEY!!"),
    ("SHIELD", "TEXT_SHIELD", "SHIELD!"),
    ("WEAPON", "TEXT_WEAPON", "WEAPON!"),
    ("LIFE", "TEXT_LIFE", "LIFE!"),
    ("AMMO", "TEXT_AMMO", "AMMO!"),
    ("CHANGER", "TEXT_CHANGER", "CHANGE!"),
    ("CODE", "TEXT_CODE", "CODE:"),
    ("PUZZLE", "TEXT_PUZZLE", "LOST"),
]

# propiedades del proyecto que activan cada mensaje (todas deben estar activas). Sin entrada o vacia:
# solo hace falta tener los mensajes del HUD activados (hudMessagesEnabled)
MESSAGE_PROPERTIES = {
    "PAUSE": (),
    "BOSS": ("hudShowBossMessage",),
    "SHIELD_LOST": ("hudShowShieldLostMessage",),
    "NEED_KEYS": ("hudShowDoorMessage",),
    "KILL_ALL": ("hudShowEnemiesWallMessage",),
    "ALL_ITEMS": ("hudShowAllItemsMessage",),
    "NEW_ITEM": ("hudShowItemsMessage",),
    "CHECK_POINT": ("hudShowChecksMessage", "checkpointsEnabled"),
    "COINS": ("hudShowCoinsMessage",),
    "KEY_FOUND": ("hudShowKeysMessage",),
    "SHIELD": ("hudShowShieldMessage",),
    "WEAPON": ("hudShowWeaponMessage",),
    "LIFE": ("hudShowLivesMessage",),
    "AMMO": ("hudShowAmmoMessage",),
    "CHANGER": ("hudShowChangerMessage",),
    "CODE": ("hudShowDoorCodeMessage",),
    "PUZZLE": ("hudShowPuzzleMessage",),
}
