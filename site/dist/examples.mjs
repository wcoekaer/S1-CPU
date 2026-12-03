export const examples={
copy:`; Copy 16 bytes from $2000 to $3000
.org $8000
        LDW  X,#$2000
        LDW  Y,#$3000
        LD   B,#16
copy:   LD   A,[X+]
        ST   [Y+],A
        DJNZ B,copy

.org $2000
.byte $53,$31,$20,$50,$52,$4F,$43,$45
.byte $53,$53,$4F,$52,$20,$38,$21,$0A`,
add:`; AB = $12FF + $0001
.org $8000
        LD   A,#$12
        LD   B,#$FF
        LD   C,#0
        LD   D,#1
        ADD  B,D
        ADC  A,C`,
call:`; Double 7 in a subroutine, then store 14
.org $8000
        LD   A,#7
        CALL twice
        ST   [$20],A
        BRA  done
twice:  ADD  A,A
        RET
done:`,
irq:`; Step EI, assert IRQ, then step into the handler.
; Clear the IRQ line before RTI to resume the loop.
.org $8000
        LD   A,#0
        EI
idle:   BRA  idle
handler: ADD A,#1
        ST   [$20],A
        RTI
.org $FFFE
.word handler`
};
