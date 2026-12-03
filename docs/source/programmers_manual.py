from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.style import WD_STYLE_TYPE

out = Path(__file__).resolve().parents[1] / 's1-programmers-manual.docx'
d = Document()
sec = d.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.left_margin = sec.right_margin = Inches(.72)
sec.top_margin, sec.bottom_margin = Inches(.75), Inches(.70)
sec.header_distance, sec.footer_distance = Inches(.35), Inches(.33)
width = 7.06
font = 'Arial'
mono = 'Courier New'
def color(s): return RGBColor.from_string(s)
def set_style(name, size, before, after, bold=False, line=1.12):
    st = d.styles[name] if name in d.styles else d.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    st.font.name, st.font.size, st.font.color.rgb, st.font.bold = font, Pt(size), color('000000'), bold
    f = st.paragraph_format
    f.space_before, f.space_after, f.line_spacing = Pt(before), Pt(after), line
    return st
set_style('Normal', 11, 0, 6.5)
set_style('Title', 30, 0, 8, True)
set_style('Heading 1', 25, 0, 8, True)
set_style('Heading 2', 14.2, 9, 5, True)
set_style('Caption', 9, 3, 3)
set_style('Table body', 9.3, 0, 0, False, 1.04)
set_style('Metadata', 9.3, 0, 7, True)
set_style('Lead', 12, 0, 8, False, 1.16)
set_style('Running', 8.4, 0, 0)
for name in ['Title', 'Heading 1','Heading 2']:
    st = d.styles[name]
    st.paragraph_format.keep_with_next = True
    rpr=st.element.get_or_add_rPr()
    el=rpr.find(qn('w:color'))
    for att in ('themeColor','themeTint','themeShade'):
        if el is not None: el.attrib.pop(qn('w:'+att),None)
    if st.element.pPr is not None:
        border=st.element.pPr.find(qn('w:pBdr'))
        if border is not None: st.element.pPr.remove(border)
def field(par, name):
    r=par.add_run()
    f=OxmlElement('w:fldSimple')
    f.set(qn('w:instr'), name)
    r._r.addnext(f)
hp=sec.header.paragraphs[0]; hp.style='Running'; hp.paragraph_format.tab_stops.add_tab_stop(Inches(width),WD_TAB_ALIGNMENT.RIGHT)
hp.add_run('S1  /  PROCESSOR ARCHITECTURE').bold=True
hp.add_run('\tISA 0.1   ·   S1-R1')
fp=sec.footer.paragraphs[0]; fp.style='Running'; fp.paragraph_format.tab_stops.add_tab_stop(Inches(width),WD_TAB_ALIGNMENT.RIGHT)
fp.add_run('Programmer and timing manual   /   Edition 0.2'); fp.add_run('\t'); field(fp,'PAGE')
d.core_properties.title='S1 Programmer and Timing Manual'
d.core_properties.subject='Instruction set 0.1 and reference timing model S1-R1'
d.core_properties.author='S1 Architecture'
def p(t, style='Normal'):
    q=d.add_paragraph(t,style)
    prev=q._p.getprevious()
    if prev is not None and prev.tag == qn('w:tbl'):
        q.paragraph_format.space_before=Pt(7)
    return q
def h(t): return d.add_heading(t,2)
def pg(t):
    q=d.add_heading(t,1)
    q.paragraph_format.page_break_before=True
def table(headers, rows, widths, monocols=(), centered=(), fs=9.3):
    assert abs(sum(widths)-width)<.02
    tab=d.add_table(rows=0,cols=len(widths)); tab.autofit=False; tab.alignment=WD_TABLE_ALIGNMENT.CENTER
    for col,w in zip(tab.columns,widths):col.width=Inches(w)
    pr=tab._tbl.tblPr
    borders=OxmlElement('w:tblBorders')
    for n in ['top','left','bottom','right','insideH','insideV']:
        e=OxmlElement('w:'+n); e.set(qn('w:val'),'single'); e.set(qn('w:sz'),'4'); e.set(qn('w:color'),'D9D9D9'); borders.append(e)
    pr.append(borders)
    mar=OxmlElement('w:tblCellMar')
    for n,val in [('top',68),('bottom',68),('left',77),('right',77)]:
        e=OxmlElement('w:'+n); e.set(qn('w:w'),str(val)); e.set(qn('w:type'),'dxa'); mar.append(e)
    pr.append(mar)
    for i,row in enumerate([headers]+rows):
        rw=tab.add_row()
        trpr=rw._tr.get_or_add_trPr(); trpr.append(OxmlElement('w:cantSplit'))
        if i==0: trpr.append(OxmlElement('w:tblHeader'))
        for j,(cell,v,w) in enumerate(zip(rw.cells,row,widths)):
            cell.width=Inches(w); cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cellpr=cell._tc.get_or_add_tcPr()
            sh=OxmlElement('w:shd'); sh.set(qn('w:fill'),'2D454B' if i==0 else ('F4F7F7' if i%2==0 else 'FFFFFF'));cellpr.append(sh)
            q=cell.paragraphs[0]; q.style='Table body'
            if j in centered:q.alignment=WD_ALIGN_PARAGRAPH.CENTER
            r=q.add_run(str(v)); r.font.size=Pt(fs); r.bold=(i==0); r.font.color.rgb=color('FFFFFF' if i==0 else '152729')
            if i>0 and j in monocols:r.font.name=mono; r.bold=True
    return tab

p('S1 Programmer and Timing Manual','Title')
p('Edition 0.2     /     Instruction set 0.1     /     Reference core S1-R1','Metadata')
p('Use this manual to encode S1 programs, implement instruction behavior and estimate execution time on an 8-bit memory bus. A register addition takes two clocks on the proposed S1-R1 core. A 16-byte forward copy takes 167 clocks including setup, with zero memory wait states.','Lead')
h('Registers and address space')
table(['Resource','Width','Purpose'],[
('A, B, C, D','8 bits','Four general registers. Each can be a source or destination.'),
('AB, CD','16 bits','Word views of the byte registers. A and C are the high bytes.'),
('X, Y','16 bits','Independent pointers with fixed, indexed and post-increment addressing.'),
('PC, SP','16 bits','Program counter and descending stack pointer.'),
('P','8 bits','Status register. Bits 4 to 0 hold IE, V, N, Z and CY in that order.')],[1.27,.84,4.95],(0,),(1,))
p('Code, data, devices and the stack share a byte-addressed 64 KiB space. A word stores its low byte first. Instructions occupy one to three bytes, and each may begin at any address. Byte results wrap at 256. Addresses, including PC and SP, wrap at 65536.')
h('Reading an encoding')
p('Opcodes and machine-code listings are hexadecimal. Clock and byte counts are decimal. In assembly, $ marks a hexadecimal number, # introduces an immediate, and brackets enclose a memory address. The destination appears first. A signed eight-bit operand uses two’s complement with a range of −128 through +127.')
table(['Pages','Use'],[
('2','Model a bus transfer, add wait states and convert clocks to elapsed time.'),
('3–4','Encode byte arithmetic, shifts, loads, stores and indexed addresses.'),
('5–6','Branch, call a subroutine, move pointers or save registers on the stack.'),
('7','Implement flag controls, interrupt entry, reset, traps and return.'),
('8','Trace a 16-byte copy and a two-byte carry chain.'),
('9','Compare the same copy on the S1, MOS 6502 and Zilog Z80.')],[.90,6.16],(),(0,))
p('Page references and cycle counts apply to this edition. S1-R1 supplies a reproducible implementation target for the S1 instruction set. Its timing values are design estimates.')

pg('Clock and bus timing')
p('The S1-R1 reference core executes one instruction at a time. Each trace reads from left to right, one symbol per clock before wait states. Counting begins with the opcode fetch and ends when the instruction commits. The next fetch belongs to the next instruction.','Lead')
table(['Symbol','Cycle','Work completed'],[
('F','Opcode fetch','Read memory at PC and advance PC by one.'),
('O','Operand fetch','Read the next encoded byte and advance PC by one.'),
('R','Data read','Read a byte of data, a stack byte or one byte of a vector.'),
('W','Data write','Write a data byte or one stack byte.'),
('I','Internal','Complete register work, calculate an address or commit a control transfer.')],[.72,1.34,5.00],(0,),(0,))
h('Implementation assumptions')
p('An eight-bit ALU handles byte operations. A dedicated 16-bit address adder handles signed displacements, addressing across pages and pointer updates. PC advances during instruction-byte transfers. SP updates during stack transfers. A visible post-increment uses one internal clock after the memory transfer.')
p('The core has a single 8-bit bus, fetches instruction bytes on demand and issues one bus transaction per F, O, R or W. Internal cycles leave the bus idle. A page crossing, including $00FF to $0100, has zero timing surcharge. The bus issues only the listed transfers, including for memory-mapped I/O.')
h('Memory wait states')
p('Each transfer may take extra clocks according to the addressed device. Hold the transfer until the device accepts it, then commit its read or write once. Add the wait clocks from all F, O, R and W cycles to the base trace length. Internal cycles retain their listed duration.')
p('For example, LD A,[$20] uses F O R. With one wait for each ROM fetch and two for the data read, it takes 3 + 1 + 1 + 2 = 7 clocks. A zero-page access can therefore take longer than an absolute access on a board that maps them to devices of different speeds.')
h('Elapsed time')
p('Time in microseconds equals clocks divided by clock frequency in MHz. Seven clocks take 7 µs at 1 MHz or 1.75 µs at 4 MHz. These sample frequencies illustrate the conversion. A hardware frequency rating requires a particular circuit, memory interface and timing measurements.')

pg('Byte arithmetic and shifts')
p('Opcodes $00–$8F have the form oooo dd ss. The top four bits choose the operation. The next two select destination d and the last two select source s. A = 0, B = 1, C = 2 and D = 3. Each form below uses one byte and two clocks, F I. Equal source and destination codes are valid.')
table(['Opcode','Assembly','Result','Flags written'],[
('00–0F','MOV d,s','Copy s into d. NOP is MOV A,A ($00).','None'),
('10–1F','ADD d,s','d = d + s','N Z CY V'),
('20–2F','ADC d,s','d = d + s + incoming CY','N Z CY V'),
('30–3F','SUB d,s','d = d − s','N Z CY V'),
('40–4F','SBC d,s','d = d − s − (1 − incoming CY)','N Z CY V'),
('50–5F','AND d,s','d = d bitwise AND s','N Z'),
('60–6F','OR d,s','d = d bitwise OR s','N Z'),
('70–7F','XOR d,s','d = d bitwise XOR s','N Z'),
('80–8F','CMP d,s','Set flags from d − s. Preserve d.','N Z CY V')],[.85,1.18,3.78,1.25],(0,1))
p('N copies result bit 7 and Z tests the eight-bit result for zero. CY marks unsigned carry on addition and means no borrow on subtraction. V marks a signed result outside −128 through +127, including any carry or borrow input. Every unlisted flag keeps its previous value.')
h('Immediate operations')
p('Add the register code r to the base opcode. All four forms read their immediate value from the second byte. Their arithmetic and comparison behavior matches the register forms.')
table(['Opcode','Assembly','Bytes','Clocks','Trace','Flags written'],[
('90+r','LD r,#u8','2','2','F O','None'),
('94+r','ADD r,#u8','2','3','F O I','N Z CY V'),
('98+r','CMP r,#u8','2','3','F O I','N Z CY V'),
('9C+r','AND r,#u8','2','3','F O I','N Z')
],[.91,1.63,.72,.78,1.12,1.90],(0,1,4),(2,3))
h('Single bit shifts and rotates')
p('Each form uses one byte and two clocks, F I. The result is stored in r. All four write N, Z and CY, and preserve V and IE.')
table(['Opcode','Assembly','Operation'],[
('D0+r','LSL r','Shift left. Old bit 7 enters CY and zero enters bit 0.'),
('D4+r','LSR r','Shift right. Old bit 0 enters CY and zero enters bit 7.'),
('D8+r','ROL r','Shift left. Old bit 7 enters CY and incoming CY enters bit 0.'),
('DC+r','ROR r','Shift right. Old bit 0 enters CY and incoming CY enters bit 7.')],[1.0,1.25,4.81],(0,1))

pg('Memory instructions')
p('LD copies one byte from the effective address into r. ST copies r to that address. All forms preserve P. Add the byte-register code to each listed base except $FE, which selects r in a descriptor. A slash in a trace shows the read or write alternative for the paired LD and ST forms.','Lead')
table(['Address','LD / ST opcode','Bytes','Clocks','Trace'],[
('[zp]','A0+r / A4+r','2','3','F O R/W'),
('[abs]','A8+r / AC+r','3','4','F O O R/W'),
('[X]','B0+r / B4+r','1','2','F R/W'),
('[Y]','B8+r / BC+r','1','2','F R/W'),
('[X+]','C0+r / C4+r','1','3','F R/W I'),
('[Y+]','C8+r / CC+r','1','3','F R/W I'),
('[X+s8]','FE / FE','3','5','F O O I R/W'),
('[Y+s8]','FE / FE','3','5','F O O I R/W'),
('[SP+s8]','FE / FE','3','5','F O O I R/W')],[1.3,1.75,.7,.8,2.51],(0,1,4),(2,3))
h('Direct and pointer addressing')
p('Zero page combines a zero high byte with the next instruction byte. For a numeric address from $0000 to $00FF the assembler defaults to zero page. Forcing absolute emits both address bytes, low then high. The byte string A0 20 loads A from $0020. The absolute encoding A8 20 00 reads the same byte in one additional clock.')
p('A plain [X] or [Y] transfer uses the current pointer and leaves it fixed. The post-increment forms access the original pointer, then advance it by one. LD A,[X+] with X = $FFFF reads $FFFF and leaves X = $0000. The pointer update completes before IRQ recognition.')
h('Indexed descriptor')
p('For opcode $FE, fetch the descriptor byte followed by a signed displacement. Bits 7–5 must be zero. Bit 4 selects LD (0) or ST (1). Bits 3–2 select X (0), Y (1) or SP (2). Bits 1–0 select r. Add the sign-extended displacement to the base, wrap to 16 bits, and leave the base fixed.')
p('FE 0B 03 loads D from [SP+3]. FE 15 FE stores B at [Y−2]. A reserved base or a nonzero high bit traps immediately after the descriptor fetch. Page 7 gives the exception trace.')

pg('Branches and subroutines')
p('For every relative transfer, take PC immediately after the displacement byte and add the signed displacement, wrapping to 16 bits. Each conditional branch occupies two bytes and preserves every flag. A false condition takes two clocks (F O). A true condition takes three (F O I).','Lead')
table(['Opcode','Branch','Takes the branch when','Opcode','Branch','Takes the branch when'],[
('E0','BEQ','Z = 1','E1','BNE','Z = 0'),
('E2','BCS','CY = 1','E3','BCC','CY = 0'),
('E4','BMI','N = 1','E5','BPL','N = 0'),
('E6','BVS','V = 1','E7','BVC','V = 0')],[.75,.73,2.05,.75,.73,2.05],(0,1,3,4))
h('Other transfers')
table(['Opcode','Assembly','Bytes','Clocks','Trace','Effect'],[
('E8','BRA rel','2','3','F O I','Always take the relative branch.'),
('E9','JMP abs','3','3','F O O','Load PC from the low and high operand bytes.'),
('EA','CALL abs','3','6','F O O W W I','Push the following PC and jump to abs.'),
('EB','RET','1','4','F R R I','Pop the return address into PC.'),
('EC+r','DJNZ r,rel','2','3 / 4','F O I (+I)','Decrement r. Branch when the result is nonzero.'),
('F7','JMP w','2','3','F O I','Load PC from word register w.')],[.68,1.21,.53,.67,1.50,2.47],(0,1,4),(2,3),9.0)
p('BRA, JMP, CALL, RET and DJNZ preserve P. DJNZ wraps its byte result modulo 256. A pass that falls through takes three clocks. A taken branch takes four. In a bottom-tested loop, initial count $00 encodes 256 passes. A true zero-length operation needs a test before entering that loop.')
h('Return address example')
p('At $4000, EA 00 60 calls $6000. The saved PC is $4003. With SP initially $0200, CALL writes $40 at $01FF, then $03 at $01FE, and leaves SP at $01FE. RET reads those bytes low first and resumes at $4003. A call followed immediately by a return uses ten clocks plus any memory waits.')
p('The operand after JMP w is a whole word-register selector. Codes 0 through 4 select AB, CD, X, Y and SP. For example, F7 03 jumps to the address in Y. Any other selector traps at the opcode address.')

pg('Word registers and stack')
p('AB shares storage with A and B, and CD shares storage with C and D. A and C supply the high bytes. X and Y have independent storage. The pointer operations in this table preserve P.','Lead')
table(['Opcode','Assembly','Bytes','Clocks','Trace','Operation'],[
('F0','LDW X,#u16','3','3','F O O','Load X from a little-endian immediate.'),
('F1','LDW Y,#u16','3','3','F O O','Load Y from a little-endian immediate.'),
('F2','ADDP X,#s8','2','3','F O I','Add signed displacement to X.'),
('F3','ADDP Y,#s8','2','3','F O I','Add signed displacement to Y.'),
('F4','MOVW wd,ws','2','4','F O I I','Copy the full source word to the destination.')],[.72,1.36,.55,.63,1.14,2.66],(0,1,4),(2,3),9.1)
p('MOVW packs the destination selector into the high nibble of its second byte and the source selector into the low nibble. In either position 0 = AB, 1 = CD, 2 = X, 3 = Y and 4 = SP. Both selectors must be valid. F4 20 copies AB to X. F4 42 copies X to SP.')
h('Saving and restoring registers')
table(['Opcode','Assembly','Selector','Bytes','Clocks','Trace'],[
('F5','PUSH t','A, B, C, D or P','2','3','F O W'),
('F5','PUSH t','X or Y','2','4','F O W W'),
('F6','POP t','A, B, C, D or P','2','3','F O R'),
('F6','POP t','X or Y','2','4','F O R R')],[.8,1.20,1.80,.72,.80,1.74],(0,1,5),(3,4))
p('The selector occupies the whole second byte. Codes 0–6 select A, B, C, D, X, Y and P respectively. A push decrements SP before each write. A pop reads at SP, then increments SP. Words push high then low, and pop low then high. SP wraps at the address-space boundary.')
p('PUSH preserves all flags, including when it saves P. POP into A, B, C, D, X or Y also preserves P. POP P replaces the five implemented flags. Bits 7–5 always read as zero and ignore writes. The restored IE is effective at the next instruction boundary.')
h('A local stack slot')
p('After CALL, [SP] contains the low return byte and [SP+1] contains the high byte. If the caller first pushed A, that saved byte is at [SP+2] on entry to the callee. FE 08 02 loads A from that slot in five clocks and leaves SP fixed.')

pg('Status and exception entry')
p('IE enables the level-sensitive external IRQ. The core samples IRQ at instruction boundaries, after all effects of the preceding instruction. EI, DI, POP P and RTI affect the next boundary. Reset has highest priority. A synchronous trap completes before an IRQ can be accepted.')
table(['Opcode','Instruction','Bytes','Clocks','Trace','Effect on P or PC'],[
('F8 / F9','EI / DI','1','2','F I','Set / clear IE.'),
('FC / FD','CLC / SEC','1','2','F I','Clear / set CY.'),
('FA','RTI','1','5','F R R R I','Restore P, then pop PC low and high.'),
('FB','BRK','1','6','F W W W R R','Save following PC and P. Clear IE.'),
('FF','Illegal','1','6','F W W W R R','Save faulting PC and P. Clear IE.')],[.82,1.03,.55,.68,1.70,2.28],(0,1,4),(2,3),9)
h('Vectors and frames')
table(['Vector','Event','Clocks','Trace','Saved address'],[
('$FFFA','BRK or illegal','6 or 7','See exception rules below.','Next PC for BRK, opcode PC for illegal.'),
('$FFFC','Reset release','3','I R R','Vector supplies PC directly.'),
('$FFFE','Maskable IRQ','6','I W W W R R','Next instruction address.')],[.87,1.21,.65,1.99,2.34],(0,),(2,),9.1)
p('BRK, illegal encoding and IRQ push the saved PC high, PC low and old P, in that order, then clear IE. The last two R clocks fetch the vector low byte followed by the high byte. At the handler entry, [SP] holds old P, [SP+1] the low PC and [SP+2] the high PC. RTI reverses this sequence.')
p('An illegal $FF traps in six clocks. An invalid selector after F4, F5, F6, F7 or FE traps in seven, F O W W W R R. For FE, the core validates the descriptor before fetching the displacement. The attempted instruction makes no data access or destination update before exception entry. Returning through RTI to the saved faulting PC retries it.')
p('On reset release, set A through D, X, Y and P to zero and SP to $0200. Read the two-byte word at $FFFC into PC. The three-clock reset entry begins after reset is released. External reset hold time and the fetch of the first handler or reset instruction fall outside the entry totals.')
p('If IRQ remains asserted when RTI restores IE = 1, the core can accept it again at that boundary. IRQ recognition adds the six entry clocks to time already spent finishing the interrupted instruction.')

pg('Worked timing examples')
p('Place the following program at $8000. It copies 16 bytes forward from $2000 to $3000. The two pointers finish at $2010 and $3010, and B finishes at zero. The four-byte loop starts at $8008.','Lead')
table(['Address','Machine bytes','Assembly','Clocks'],[
('$8000','F0 00 20','LDW X,#$2000','3'),
('$8003','F1 00 30','LDW Y,#$3000','3'),
('$8006','91 10','LD B,#16','2'),
('$8008','C0','copy: LD A,[X+]','3'),
('$8009','CC','ST [Y+],A','3'),
('$800A','ED FC','DJNZ B,copy','4 taken / 3 final')],[1.02,1.43,2.91,1.70],(0,1,2),(3,))
p('The next PC after DJNZ is $800C. Its displacement $FC represents −4, so a taken branch returns to $8008. Setup costs eight clocks. Each of the first 15 passes costs ten, and the last costs nine. Total execution time is 8 + 15 × 10 + 9 = 167 clocks.')
h('Scaling the copy')
p('For N bytes, including initialization and ending at loop exit, the total is 10N + 7 for 1 ≤ N ≤ 256. Load B with $00 for N = 256. For 16 bytes, the zero-wait time is 167 µs at 1 MHz or 41.75 µs at 4 MHz. The steady-state rate approaches one copied byte per ten clocks.')
p('Each pass fetches four instruction bytes, reads one source byte and writes one destination byte. Setup fetches eight instruction bytes. If each of the 72 code-byte fetches incurs one wait and each of the 16 destination writes incurs two waits, total time rises to 167 + 72 + 32 = 271 clocks.')
h('Addition across two bytes')
table(['Bytes','Assembly','Input and result','Clocks'],[
('17','ADD B,D','$FF + $01 gives $00 with CY = 1.','2'),
('22','ADC A,C','$12 + $00 + 1 gives $13 with CY = 0.','2')],[.75,1.30,4.14,.87],(0,1),(3,))
p('Initially AB = $12FF and CD = $0001. The low-byte ADD generates carry for the high-byte ADC, which leaves AB = $1300. The sequence uses two instruction bytes and four clocks. Final Z describes the high-byte result. To subtract CD from AB in four clocks, use SUB B,D ($37) followed by SBC A,C ($42).')
pg('Copy timing on three processors')
p('The same forward copy moves 16 bytes from $2000 to $3000 on each processor. All three routines start by setting up their own addresses and counter. The timing covers setup through the final copy or branch, with zero wait states and no interrupts. It excludes reset, subroutine entry and return.','Lead')
table(['Processor','Setup','Copy phase','Total clocks','Code bytes'],[
('S1-R1','8','15 × 10 + 9 = 159','167','8 + 4 = 12'),
('NMOS 6502','20','15 × 18 + 17 = 287','307','16 + 8 = 24'),
('Z80','30','15 × 21 + 16 = 331','361','9 + 2 = 11')],[1.43,.73,2.02,1.22,1.66],(),(1,3,4))
p('The table counts full 6502 clock periods and Z80 T-states. One T-state lasts one clock period. Code bytes show setup plus the stored loop body. The 6502 additionally uses four data bytes in zero page for its two pointers.')
h('How the routines use their clocks')
p('S1-R1. LDW X,#$2000, LDW Y,#$3000 and LD B,#16 use 3 + 3 + 2 clocks. The two post-increment transfers take three clocks each. DJNZ takes four to repeat and three to finish. Page 8 gives the assembled program.')
p('NMOS 6502. Allocate src and dst as two separate zero-page words. LDY #0 (2), STY src (3), STY dst (3), LDA #$20 (2), STA src+1 (3), LDA #$30 (2), STA dst+1 (3) and LDX #16 (2) initialize the copy. Each pass executes LDA (src),Y (5), STA (dst),Y (6), INY (2), DEX (2) and BNE (3 taken, 2 final). Y ranges from 0 to 15. Neither the indexed load nor the taken branch crosses a page.')
p('Z80. LD HL,$2000, LD DE,$3000 and LD BC,16 take ten T-states each. The two-byte LDIR instruction copies (HL) to (DE), advances both pointers and decrements BC. It takes 21 T-states on each pass that repeats and 16 when BC reaches zero.')
h('Clock rates and elapsed time')
p('At an equal 1 MHz, these totals correspond to 167, 307 and 361 µs respectively. At 4 MHz, the Z80 routine takes 90.25 µs. Actual time depends on the clock and memory of each machine. The S1 figure comes from the proposed reference core. The 6502 and Z80 figures apply to the exact instruction sequences above.')
def source_link(label,url):
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    q=d.add_paragraph()
    part=q.part
    rel=part.relate_to(url,RT.HYPERLINK,is_external=True)
    link=OxmlElement('w:hyperlink');link.set(qn('r:id'),rel)
    run=OxmlElement('w:r');pr=OxmlElement('w:rPr')
    col=OxmlElement('w:color');col.set(qn('w:val'),'23595C');pr.append(col)
    ul=OxmlElement('w:u');ul.set(qn('w:val'),'single');pr.append(ul)
    run.append(pr);txt=OxmlElement('w:t');txt.text=label;run.append(txt);link.append(run);q._p.append(link)
source_link('MOS Technology, MCS6500 Microcomputer Family Programming Manual, January 1976','https://www.bitsavers.org/components/mosTechnology/6500-50A_MCS6500pgmManJan76.pdf')
source_link('Zilog, Z80 CPU User Manual, LDIR, pp. 132–133','https://www.zilog.com/docs/z80/um0080.pdf')
d.save(out)
