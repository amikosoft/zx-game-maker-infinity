' ----------------------------------------------------------------
' Paginacion de memoria en Next con los mismos nombres que memorybank.bas del 128K
' (SetBank / GetBank), para que el motor no cambie: el banco de 16K va a $C000-$FFFF.
'
' Se usa la MMU (NextReg $56 y $57 = paginas de 8K de $C000 y $E000) en lugar del puerto
' $7FFD y la variable BANKM, que en Next sin sistema operativo pueden no estar activos.
' Los numeros de banco son los mismos que en 128K (banco n = paginas 2n y 2n+1).
'
' Todo cambio de $C000 pasa por SetBank, que anota el banco en nextBankC000 antes de paginarlo:
' la interrupcion de la musica pagina su banco y despues deja el de nextBankC000 (leer la MMU con
' GetReg usa dos puertos y la interrupcion podria colarse entre ellos).
' ----------------------------------------------------------------

#ifndef __LIBRARY_MEMORYBANK__
#define __LIBRARY_MEMORYBANK__

' Banco paginado en $C000 (el .nex arranca con el banco 0)
Dim nextBankC000 As UByte = 0

' Pagina el banco bankNumber en $C000
Sub FASTCALL SetBank(bankNumber As UByte)
    ASM
        ld (_nextBankC000),a
        add a,a
        DB $ED,$92,$56          ; nextreg $56,a
        inc a
        DB $ED,$92,$57          ; nextreg $57,a
    END ASM
End Sub

' Banco paginado en $C000
#define GetBank() nextBankC000

#endif
