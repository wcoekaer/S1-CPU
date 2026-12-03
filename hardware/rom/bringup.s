; 32 KiB external ROM at $8000. External SRAM at $0000-$7FFF.
.org $8000
start:  LDW X,#$0200
        LD A,#0
        LD B,#16
fill:   ST [X+],A
        ADD A,#1
        DJNZ B,fill
        LDW X,#$0200
        LD A,#0
        LD B,#16
verify: LD C,[X+]
        CMP C,A
        BNE fault
        ADD A,#1
        DJNZ B,verify
        LD A,#$A5
        ST [$6000],A
done:   BRA done
fault:  LD A,#$5A
        ST [$6000],A
stop:   BRA stop
.org $FFFA
.word fault,start,fault
