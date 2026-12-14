#include <zx0.bas>
#include <retrace.bas>
#include <keys.bas>
#include <memorybank.bas>

#include "definitions.bas"
' #include "dataLoader.bas"

' #ifdef GAME_LANGUAGE_ES
'     #include "texts_es.bas"
' #Else
'     #include "texts.bas"
' #endif

    #include "128/im2.bas"
    #include "128/vortexTracker.bas"
    ' #include "128/functions.bas"

    #ifdef MUSIC_ENABLED
        ' VortexTracker_Init()
        IM2Start(@VortexTracker_NextNote)
    #endif

#ifdef TURBO_LOAD
    #include "../../../output/dataLoaderTurbo.bas"
#else
    #include "functionsBas/dataLoader.bas"
#endif
'loadDataFromTape()

' #include "graphicsInitializer.bas"
#include "lib/GuSpritesConfig.bas"
#include "lib/GuSprites.zxbas"

#include "functionsBas/beepFx.bas"

' #ifdef CUSTOM_FONT_ENABLED
'     #ifdef CUSTOM_FONT_BOLD_ALL
'         #include "fnts/Glow.fnt.bas"
'     #endif
    
'     #ifdef CUSTOM_FONT_BOLD_MAYUS
'         #include "fnts/Fuente.fnt.bas"
'     #endif
    
'     #ifdef CUSTOM_FONT_MEDIEVAL
'         #include "fnts/Clasico.fnt.bas"
'     #endif
' #endif

#include "functionsBas/functions.bas"

' #INCLUDE <scrbuffer.bas>
' #include "screens.bas"

#include "bullet.bas"
#include "enemies.bas"
#include "draw.bas"
#include "protaMovement.bas"
#include "screensFlow.bas"

' codigo de GuSprites: lo ultimo para que quede fuera de la memoria contendida
#include "lib/GuSpritesCore.zxbas"
GuSpritesCore() ' no hace nada (salta al final); evita que el compilador la elimine

'graphicsInitializer.bas
InitGFXLib()


SetTileset(@tileSet(0,0))


#ifdef CUSTOM_FONT_ENABLED
    DIM customfont(95,7) AS UBYTE at CUSTOM_FONT_ADDRESS
    POKE UInteger 23606,@customfont(0,0)-256
#endif

#ifdef ULA_PLUS_VALIDATION
    #include "../../../output/tiles_ulacolors.bas"
#endif

#ifdef WAIT_PRESS_KEY_AFTER_LOAD
    ' If firstLoad Then
    '     firstLoad = 0
        pauseUntilPressKey()
    ' End If
#endif

#ifdef CREDITS_SCREEN_ENABLED
    loadScreen(CREDITS_SCREEN_ADDRESS)
    pauseUntilPressKey()
#endif

' waitretrace


#ifdef PASSWORD_ENABLED
    'passwordScreen()
    dim curpass as ubyte
    dim validPassword as ubyte = 1
    
    Ink INK_VALUE: Paper PAPER_VALUE: Border BORDER_VALUE: BRIGHT BRIGHT_VALUE: FLASH 0
        
    Do 
        Cls
        validPassword = 1
        Print AT 10, 10; TEXT_PASSWORD
        
        For i=0 To passwordLen - 1
            ' While GetKeyScanCode(): Wend
            waitForReleaseKey()
            curpass = GetKey
            Print AT 12, 10 + i; chr(curpass)
            ' Print AT 12, 10 + i; "*"
            If curpass <> password(i) Then
                validPassword = 0
            End If
        Next i
    loop while validPassword = 0
#endif

showMenu()

#ifdef TURBO_LOAD
    #include "functionsBas/turboLoad.bas"
#endif
