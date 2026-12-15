' todas las pantallas oscuras hasta la siguiente partida (finalBossMode / allItemsMode darkness)
' se incluye en linea donde se activa (jefe final, todos los items)
finalDark = 1
screenIsDark = 1
#ifdef SPRITES_ALT_DARK
    ' con linterna se sigue viendo con luz: se queda el juego de sprites que hubiera
    if SCREEN_LOOKS_DARK then spritesAlt = 1
#endif
mapDraw(0)
