#ifdef SHOOTING_ENABLED
    bulletPositionX = 0
#endif
#ifdef SIDE_VIEW
    jumpCurrentKey = jumpStopValue
#endif

invincible = 0

currentLife = INITIAL_LIFE

#ifdef ENERGY_ENABLED
    currentEnergy = INITIAL_ENERGY
#endif

#ifdef SECOND_CHARACTER_ENABLED
    #ifndef SECOND_CHARACTER_MENU
        protaCharacter = 0 ' con menu se queda el personaje elegido
    #endif
#endif

#ifdef KEYS_ENABLED
    currentKeys = 0
#EndIf

#ifdef KEYS2_ENABLED
    currentKeys2 = 0
#endif

#ifdef LEVELS_MODE
    currentLevel = 0
#endif

#ifdef ARCADE_MODE
    currentItems = 0
#Else
    #ifdef ITEMS_COUNTDOWN_ENABLED
        currentItems = itemsToFind
    #Else
        currentItems = 0
    #EndIf
#endif

' solo objetos: los atributos de la fila (si los hay) no estan en el estado inicial y se dejan
dim rvObject as ubyte
For i = 0 To SCREENS_COUNT
    For rvObject = 0 To MAX_ITEMS_COUNT_INDEX
        poke SCREEN_OBJECTS_DATA_ADDRESS + cast(uinteger, i) * SCREEN_ROW_SIZE + rvObject, peek(SCREEN_OBJECTS_INITIAL_DATA_ADDRESS + cast(uinteger, i) * (MAX_ITEMS_COUNT_INDEX + 1) + rvObject)
    Next rvObject
Next i

For i = 0 To SCREENS_COUNT
    screensStatus(i) = SCREEN_STATUS_NOT_VISITED
Next i
#ifdef SCREEN_PUZZLE_ENABLED
    puzzleSum = 0
    puzzleBack = 0
#endif
#ifdef HISCORE_ENABLED
    score = 0
#endif

#ifdef AMMO_ENABLED
    currentAmmo = INITIAL_AMMO
#endif
#ifdef GAME_DARKNESS
    finalDark = 0
#endif
#ifdef AMMO_DISTANCE
    ammoLevel = 1
    currentBulletDistance = BULLET_DISTANCE_PART
#endif

#ifdef IN_GAME_TEXT_ENABLED
    #ifndef ARCADE_MODE
        #ifdef IS_TEXT_ADVENTURE
            currentAdventureState = 1
        #endif
    #endif
#endif

#ifdef MUSIC_ENABLED
    musicPlayed = 0
#endif

#ifdef COINS_ENABLED
    protaCoins = PROTA_INITIAL_COINS
#endif

#ifdef LEVELS_MODE
    #ifdef LEVEL_RESTART_ON_DEATH
        levelStartKeys = currentKeys
        levelStartItems = currentItems
        #ifdef KEYS2_ENABLED
            levelStartKeys2 = currentKeys2
        #endif
    #endif
#endif

#ifdef WEAPON_ENABLED
    hasWeapon = 0
#endif
#ifdef LANTERN_ENABLED
    lanternOn = 0
#endif
#ifdef GLIDER_ENABLED
    hasGlider = 0
    #ifdef GLIDER_COUNTER
        gliderFuel = 0
    #endif
#endif
