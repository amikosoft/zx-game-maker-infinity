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

screenObjects = screenObjectsInitial

For i = 0 To SCREENS_COUNT
    screensStatus(i) = SCREEN_STATUS_NOT_VISITED
Next i
#ifdef HISCORE_ENABLED
    score = 0
#endif

#ifdef AMMO_ENABLED
    currentAmmo = INITIAL_AMMO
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
    #endif
#endif

#ifdef WEAPON_ENABLED
    hasWeapon = 0
#endif
