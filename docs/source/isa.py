from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor as color
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from pathlib import Path
from xml.sax.saxutils import escape

path = Path(__file__).resolve().parents[1] / 's1-isa-v0.1.pdf'
font_dir = Path('/System/Library/Fonts/Supplemental')
for tag, filename in [('Text','Arial.ttf'),('Bold','Arial Bold.ttf'),('Mono','Courier New Bold.ttf'),('Serif','Georgia.ttf')]:
    pdfmetrics.registerFont(TTFont(tag,str(font_dir/filename)))
pdfmetrics.registerFontFamily('Text',normal='Text',bold='Bold')
c=canvas.Canvas(str(path),pagesize=letter)
c.setTitle("S1 | 8-bit instruction set architecture, v0.1")
c.setSubject("Programmer's model, binary encoding and execution semantics")
c.setAuthor("S1 architecture design")
W,H=letter
M=44
R=W-M
area=R-M
ink='#132728'
teal='#116864'
muted='#455d5d'
rule='#c8d4cf'
pale='#eaf2ed'
paper='#fffef9'
def txt(x,y,s,face='Text',size=10,fill=ink):
    c.setFillColor(color(fill)); c.setFont(face,size); c.drawString(x,H-y,s)
def right(x,y,s,face='Text',size=10,fill=ink):
    c.setFillColor(color(fill)); c.setFont(face,size); c.drawRightString(x,H-y,s)
def line(x,y,xx,yy,col=rule,lw=.65):
    c.setStrokeColor(color(col)); c.setLineWidth(lw); c.line(x,H-y,xx,H-yy)
def rect(x,y,w,h,fill):
    c.setFillColor(color(fill)); c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def para(y,s,size=10.2,leading=14.2,x=M,width=area,fill=ink,face='Text'):
    style=ParagraphStyle("p",fontName=face,fontSize=size,leading=leading,textColor=color(fill),alignment=TA_LEFT)
    p=Paragraph(s,style)
    _,h=p.wrap(width,730)
    p.drawOn(c,x,H-y-h)
    return y+h
def h2(y,s):
    txt(M,y+14,s,'Bold',14,teal); return y+21
def page(n,heading):
    rect(0,0,W,H,paper)
    txt(M,35,'S1', 'Mono',14,teal)
    txt(M+27,34,'/   INSTRUCTION SET ARCHITECTURE','Bold',8.6,muted)
    right(R,34,'VERSION 0.1', 'Mono',8.5,muted)
    line(M,45,R,45)
    txt(M,87,heading,'Serif',30)
    line(M,749,R,749)
    txt(M,766,'S1  /  8-BIT PROGRAMMER\'S REFERENCE','Bold',8,muted)
    right(R,766,f'{n} / 4','Mono',8.5,muted)
def end(y):
    assert y<742, y
    c.showPage()
def table(y,headers,rows,widths,faces=None,step=21,fs=9.2):
    assert sum(widths)==area, (sum(widths),area)
    offs=[M+8]
    for w in widths[:-1]: offs.append(offs[-1]+w)
    rect(M,y,area,19,pale)
    for j,h in enumerate(headers): txt(offs[j],y+13,h,'Bold',8,teal)
    y+=19
    faces=faces or ['Mono']+['Text']*(len(headers)-1)
    for row in rows:
        for j,v in enumerate(row):
            assert pdfmetrics.stringWidth(v,faces[j],fs)<widths[j]-9,(v,widths[j])
            txt(offs[j],y+step*.68,v,faces[j],fs)
        y+=step
        line(M,y,R,y)
    return y
def code(y, rows):
    height=20+15*len(rows)
    rect(M,y,area,height,'#162e30')
    for i,(a,b,d) in enumerate(rows):
        base=y+19+15*i
        txt(M+13,base,a,'Mono',9.5,'#8ed9c0')
        txt(M+103,base,b,'Mono',10.2,'#ffffff')
        txt(M+319,base,d,'Text',9.6,'#d6e9df')
    return y+height
def link(x,y,label,url):
    txt(x,y,label,'Bold',9,teal)
    wid=pdfmetrics.stringWidth(label,'Bold',9)
    line(x,y+2,x+wid,y+2,teal,.55)
    c.linkURL(url,(x,H-y-3,x+wid,H-y+10),relative=0)
    return x+wid+15
mos='https://www.bitsavers.org/components/mosTechnology/6500-50A_MCS6500pgmManJan76.pdf'
z80='https://www.zilog.com/docs/z80/um0080.pdf'
arm='https://documentation-service.arm.com/static/5f04abc8dbdee951c1cdc9f7'
page(1,'The S1 processor')
y=para(103,'A byte-wide CPU for small ROMs and hand-written assembly. Four equal data registers keep both operands in a one-byte arithmetic instruction. Two independent pointers let a loop walk through source and destination buffers while all four data registers stay available.',11.2,16)
y=h2(y+15,'Programmer\'s model')
y=table(y,['RESOURCE','WIDTH','USE'],[
 ('A, B, C, D','8 bits each','Equal operands for arithmetic, logic, shifts, loads and stores.'),
 ('X, Y','16 bits each','Independent address registers. Each supports post-increment.'),
 ('AB, CD','16-bit views','A and C are the high bytes. B and D are the low bytes.'),
 ('PC, SP','16 bits each','Byte-addressed program counter and descending stack pointer.'),
 ('P','8 bits','Carry, zero, negative, overflow and interrupt enable.'),
], [99,93,332],step=22)
y=para(y+9,'A single 64 KiB address space holds code, data and memory-mapped I/O. Words are little-endian. Instructions occupy one to three bytes, may start at any byte and use one opcode byte apiece.')
y=h2(y+12,'Copy 16 bytes from $2000 to $3000')
y=code(y,[
 ('F0 00 20','LDW  X,#$2000','Source pointer'),
 ('F1 00 30','LDW  Y,#$3000','Destination pointer'),
 ('91 10','LD   B,#16','Count in decimal'),
 ('C0','copy: LD  A,[X+]','Read a byte, then advance X'),
 ('CC','      ST  [Y+],A','Write a byte, then advance Y'),
 ('ED FC','      DJNZ B,copy','Decrement B and branch back 4'),
])
y=para(y+8,'The loop body occupies four bytes. On a simple byte-wide bus that fetches each instruction as executed, each pass uses four instruction-byte fetches, one data read and one data write. Internal cycles and memory wait states depend on the hardware.')
y=h2(y+11,'What the four bytes buy')
y=para(y,'For the same 16-byte forward copy with pointers and counts prepared, a 6502 loop using LDA (src),Y / STA (dst),Y / INY / DEX / BNE takes eight bytes with Y initially zero. A Z80 fits the whole copy into the two-byte LDIR instruction. The S1 takes four bytes and lets the program insert any register operation between the load and store. These are loop-body sizes and exclude setup and return.')
y=para(y+8,'The 6502 contributes zero page and relative branches. The Z80 contributes register-held addresses and counted loops. For comparison, Cortex-M0+ Thumb uses 16- and 32-bit encodings. The S1 targets smaller encodings for byte work and a decode path that is easy to trace by hand.')
x=link(M,y+16,'MOS MCS6500 manual',mos); x=link(x,y+16,'Zilog Z80 CPU manual',z80); link(x,y+16,'Arm Cortex-M0+ guide',arm)
end(y+21)

page(2,'Data operations')
y=para(103,'All opcode values are hexadecimal. Byte register codes are A = 0, B = 1, C = 2 and D = 3. The destination is written first. Brackets denote a memory access and # denotes a literal.')
y=h2(y+13,'00-8F   /   Register-to-register')
y=para(y,'The high nibble selects the operation. Bits 3-2 select the destination d and bits 1-0 select the source s. Every combination is valid, including equal operands. Each instruction is one byte.')
y=table(y+8,['RANGE','OP','RESULT','FLAGS WRITTEN'],[
 ('00-0F','MOV','d = s','none'),
 ('10-1F','ADD','d = d + s','N Z CY V'),
 ('20-2F','ADC','d = d + s + CY','N Z CY V'),
 ('30-3F','SUB','d = d - s','N Z CY V'),
 ('40-4F','SBC','d = d - s - (1 - CY)','N Z CY V'),
 ('50-5F','AND','d = d AND s','N Z'),
 ('60-6F','OR','d = d OR s','N Z'),
 ('70-7F','XOR','d = d XOR s','N Z'),
 ('80-8F','CMP','Set flags from d - s and preserve d.','N Z CY V'),
], [76,66,253,129],faces=['Mono','Mono','Text','Mono'],step=18.5)
y=para(y+7,'For example, ADD B,D encodes as $10 + (1 × 4) + 3 = $17. NOP is the assembler spelling of MOV A,A ($00). XOR r,r clears a register and sets N and Z from the result.')
y=h2(y+11,'90-DF   /   Immediate, memory and shift operations')
y=para(y,'Add the byte register code r to each base below. Length includes the opcode and all operands. For example, ST [Y+],D is $CC + 3 = $CF.')
y=table(y+7,['BASE','INSTRUCTION','BYTES','BASE','INSTRUCTION','BYTES'],[
 ('90','LD r,#u8','2','94','ADD r,#u8','2'),
 ('98','CMP r,#u8','2','9C','AND r,#u8','2'),
 ('A0','LD r,[zp]','2','A4','ST [zp],r','2'),
 ('A8','LD r,[abs]','3','AC','ST [abs],r','3'),
 ('B0','LD r,[X]','1','B4','ST [X],r','1'),
 ('B8','LD r,[Y]','1','BC','ST [Y],r','1'),
 ('C0','LD r,[X+]','1','C4','ST [X+],r','1'),
 ('C8','LD r,[Y+]','1','CC','ST [Y+],r','1'),
 ('D0','LSL r','1','D4','LSR r','1'),
 ('D8','ROL r','1','DC','ROR r','1'),
], [47,157,58,47,157,58],faces=['Mono']*6,step=17.1)
y=para(y+7,'zp supplies the low address byte and implies a zero high byte. abs supplies low then high. A direct numeric address in $0000-$00FF assembles to zero page by default. Forcing abs keeps a three-byte instruction. [X+] and [Y+] access the old pointer, then increment it by one.')
end(y)

page(3,'Branches, stack and control')
y=para(103,'Relative operands are signed bytes measured from the next instruction. The range is -128 to +127. Pairing inverse conditions in adjacent opcode slots makes it easy to invert a branch.')
y=h2(y+10,'E0-EF   /   Control flow')
y=table(y,['OPCODE','ACTION','OPCODE','ACTION'],[
 ('E0 / E1','BEQ / BNE    Z = 1 / 0','E2 / E3','BCS / BCC    CY = 1 / 0'),
 ('E4 / E5','BMI / BPL    N = 1 / 0','E6 / E7','BVS / BVC    V = 1 / 0'),
 ('E8','BRA rel','E9','JMP abs'),
 ('EA','CALL abs','EB','RET'),
 ('EC+r','DJNZ r,rel','', ''),
], [70,189,70,195],faces=['Mono','Mono','Mono','Mono'],step=19)
y=para(y+6,'Branches and DJNZ occupy two bytes. Direct JMP and CALL occupy three, RET one. DJNZ decrements its register modulo 256 and branches on a nonzero result. It preserves P. A loop entered with a count of zero executes 256 times when DJNZ is at the bottom.')
y=h2(y+10,'F0-FF   /   Pointer and system operations')
y=table(y,['OPCODE','INSTRUCTION','BYTES','EFFECT'],[
 ('F0 / F1','LDW X/Y,#u16','3','Load a word literal, low byte first.'),
 ('F2 / F3','ADDP X/Y,#s8','2','Add a signed byte to the selected pointer.'),
 ('F4','MOVW wd,ws','2','Copy a 16-bit register value.'),
 ('F5 / F6','PUSH t / POP t','2','Transfer one selected register to or from the stack.'),
 ('F7','JMP w','2','Load PC from the selected word register.'),
 ('F8 / F9','EI / DI','1','Set or clear the interrupt-enable bit.'),
 ('FA','RTI','1','Restore P and the saved PC.'),
 ('FB','BRK','1','Enter the software trap with the next PC saved.'),
 ('FC / FD','CLC / SEC','1','Clear or set CY.'),
 ('FE','LD / ST indexed','3','Opcode, descriptor byte, signed displacement.'),
 ('FF','reserved','1','Raise an illegal-instruction trap.'),
], [76,116,49,283],faces=['Mono','Mono','Mono','Text'],step=18.2,fs=9)
y=h2(y+9,'Operand selectors')
y=para(y,'<b>MOVW and register JMP.</b> Word codes 0-4 mean AB, CD, X, Y, SP. MOVW packs the destination in the high nibble and the source in the low nibble. JMP uses the word code as its entire operand byte. MOVW X,AB is F4 20. JMP Y is F7 03.')
y=para(y+5,'<b>PUSH and POP.</b> Operand values 0-6 mean A, B, C, D, X, Y, P. X and Y transfer a word. All other selectors in these formats are reserved and trap.')
y=para(y+5,'<b>Indexed LD and ST.</b> Descriptor bits 7-5 are zero. Bit 4 selects load (0) or store (1). Bits 3-2 select X (0), Y (1) or SP (2). Bits 1-0 select the byte register. The address is base plus signed displacement. The base stays fixed. LD D,[SP+3] is FE 0B 03. Invalid descriptors trap.')
end(y)

page(4,'Execution rules')
y=para(103,'Byte results wrap modulo 256. All address calculations, PC and SP updates, word copies and pointer arithmetic use 16 bits. A fetch or pointer increment at $FFFF wraps to $0000.')
y=h2(y+11,'Flags and multi-byte arithmetic')
y=para(y,'P bits 4..0 are IE, V, N, Z and CY. Bits 7..5 read as zero and ignore writes. Each operation preserves every flag it does not explicitly write. In particular, loads, stores, MOV, MOVW, LDW, ADDP, DJNZ and ordinary stack transfers preserve arithmetic flags. POP P and RTI restore P.')
y=para(y+6,'N copies result bit 7. Z tests whether the eight-bit result is zero. Addition sets CY on unsigned carry. Subtraction and CMP set CY when no unsigned borrow is required. V is set when the signed mathematical result, including input carry or borrow, falls outside -128..127. Every ADC and SBC uses the incoming CY. ADD, SUB and CMP start independently of CY.')
y=para(y+6,'LSL and LSR shift by one and fill with zero. ROL and ROR shift by one and fill with the old CY. Left shifts copy old bit 7 to CY. Right shifts copy old bit 0 to CY. All four update N and Z and preserve V. Immediate ADD, CMP and AND use the same flags as their register forms.')
y=code(y+10,[
 ('17','ADD B,D','Low byte of AB + CD'),
 ('22','ADC A,C','High byte, including carry'),
])
y=para(y+7,'With AB = $12FF and CD = $0001, the result in AB is $1300. SUB B,D / SBC A,C (37 42) performs the corresponding subtraction. Final Z describes the high byte alone.')
y=h2(y+11,'Stack, calls and interrupt entry')
y=para(y,'PUSH first decrements SP and then writes a byte. POP reads a byte and then increments SP. A word push writes high then low. A word pop reads low then high. CALL pushes the address immediately following the call and loads PC with the target. RET pops that exact address.')
y=table(y+8,['VECTOR','EVENT','SAVED PC'],[
 ('$FFFA','BRK / illegal encoding','Next PC for BRK, faulting opcode address for illegal.'),
 ('$FFFC','Reset','Reset loads PC directly from this vector.'),
 ('$FFFE','Maskable IRQ','Address of the next instruction to execute.'),
], [81,143,300],faces=['Mono','Text','Text'],step=21)
y=para(y+8,'Each vector holds a little-endian target. Reset has highest priority, zeroes A-D, X, Y and P, sets SP = $0200, then loads PC. IRQ is level-sensitive and accepted at instruction boundaries when IE = 1. Changes by EI, DI, POP P and RTI take effect at the following boundary.')
y=para(y+7,'IRQ, BRK and illegal entry push PC high, PC low and the old P in that order, clear IE, then load PC from the vector. A synchronous trap completes before an IRQ can be accepted. Invalid encodings trap before changing their destination or performing a data access. RTI pops P, then PC low and high. An illegal-instruction handler that resumes at the saved PC retries the instruction.')
y=para(y+7,'Memory-mapped I/O sees one data access per byte explicitly transferred. A load reads once and a store writes once. Pointer post-increment finishes before an IRQ can be accepted. Clock frequency and instruction timing are implementation decisions.')
end(y)
c.save()
