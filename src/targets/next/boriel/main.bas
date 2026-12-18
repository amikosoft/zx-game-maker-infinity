#include <zx0.bas>
#include <retrace.bas>
#include <keys.bas>
' Librería de Next de Boriel (NextReg, Layer 2, sprites de hardware, SD). Requiere --arch zxnext
#include <NextLibLite.bas>
' SetBank / GetBank del 128K con la MMU de Next (sustituye a memorybank.bas)
#include "functionsBas/nextMemory.bas"

' Velocidad de CPU de Next (NextReg $07): 0 = 3.5 MHz, 1 = 7 MHz, 2 = 14 MHz, 3 = 28 MHz
#define NEXT_CPU_SPEED 1
' Fotogramas por vuelta del bucle del juego: la velocidad no depende de la CPU (RenderFrame espera)
#define NEXT_LOOP_FRAMES 1

#include "definitions.bas"

' Graficos de Next (generados por el builder) y capa compatible con GuSprites
#include "../../../output/next/nextgfx.bas"
#include "../../../output/next/nextscreens.bas"
#include "functionsBas/nextGfx.bas"
#include "functionsBas/nextGuSprites.bas"

' Sonido: efectos de beeper y musica AY con su interrupcion (IM2)
#include "functionsBas/im2.bas"
#include "functionsBas/vortexTracker.bas"
#include "functionsBas/beepFx.bas"

#include "functionsBas/functions.bas"

#include "bullet.bas"
#include "enemies.bas"
#include "draw.bas"
#include "protaMovement.bas"
#include "screensFlow.bas"
#include "functionsBas/nextSfx.bas"

' Los datos ya van en los bancos del .nex: no hay dataLoader
NextInit()
NextReg($07, NEXT_CPU_SPEED)
#ifdef WAIT_PRESS_KEY_AFTER_LOAD
    pauseUntilPressKey()                ' con la pantalla de carga del .nex en Layer 2 (NextGfxInit la borra)
#endif
NextGfxInit()
' La IM2 cuenta los fotogramas (FRAMES) para el ritmo del bucle: sin musica no hace nada mas
#ifdef MUSIC_ENABLED
    IM2Start(@VortexTracker_NextNote)
#else
    IM2Start(@NextFrameTick)
#endif

#ifdef CUSTOM_FONT_ENABLED
    DIM customfont(95,7) AS UBYTE at CUSTOM_FONT_ADDRESS
    POKE UInteger 23606,@customfont(0,0)-256
#endif

#ifdef CREDITS_SCREEN_ENABLED
    loadScreen(CREDITS_SCREEN_ADDRESS)
    pauseUntilPressKey()
#endif

#ifdef PASSWORD_ENABLED
    dim curpass as ubyte
    dim validPassword as ubyte = 1

    Ink INK_VALUE: Paper PAPER_VALUE: NextBorder(BORDER_VALUE): BRIGHT BRIGHT_VALUE: FLASH 0

    Do
        Cls
        validPassword = 1
        Print AT 10, 10; TEXT_PASSWORD

        For i=0 To passwordLen - 1
            waitForReleaseKey()
            curpass = GetKey
            Print AT 12, 10 + i; chr(curpass)
            If curpass <> password(i) Then
                validPassword = 0
            End If
        Next i
    loop while validPassword = 0
#endif

showMenu()
