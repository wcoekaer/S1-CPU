from pathlib import Path
import sys
from hardware import *
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
c=Canvas(str(ROOT/'S1-Hardware-Guide.pdf'),pagesize=letter);c.setTitle('S1 serial CPU hardware guide')
W,H=letter
ink='#182e29';green='#175742';muted='#456556';line='#c9d5ca'
def col(v):return HexColor(v)
def t(x,y,s,size=10,font='Helvetica',fill=ink):
 c.setFillColor(col(fill));c.setFont(font,size);c.drawString(x,H-y,s)
def box(x,y,w,h,fill):
 c.setFillColor(col(fill));c.rect(x,H-y-h,w,h,stroke=0,fill=1)
def pg(n,title):
 global y
 box(0,0,W,H,'#fcfdf9');t(43,35,'S1  /  BIT-SERIAL PROCESSOR',10,'Helvetica-Bold',green);t(463,35,'HARDWARE REV A',9,'Courier-Bold',muted);box(43,44,526,1,line)
 t(43,90,title,29,'Times-Roman');t(43,762,'S1   /   Hardware interface and bring-up',9,'Helvetica',muted);t(540,762,f'{n} / 5',9,'Courier',muted);y=105
def p(s):
 global y
 a=Paragraph(s,ParagraphStyle('r',fontName='Helvetica',fontSize=10.5,leading=14.5,textColor=col(ink)));_,h=a.wrap(526,700);a.drawOn(c,43,H-y-h);y+=h+7
def h(s):
 global y
 y+=13;t(43,y,s,15,'Helvetica-Bold',green);y+=7
def table(headers,rows,widths,step=22,fs=9.3):
 global y
 box(43,y,526,18,'#dfebdf');xs=[49]
 for w in widths[:-1]:xs.append(xs[-1]+w)
 for i,v in enumerate(headers):t(xs[i],y+12,v,8,'Helvetica-Bold',green)
 y+=18
 for row in rows:
  for i,v in enumerate(row):t(xs[i],y+step*.68,str(v),fs,'Courier-Bold' if i==0 else 'Helvetica')
  y+=step;box(43,y,526,.45,line)
 y+=6
def end():
 assert y<745,y
 c.showPage()
def links(items):
 global y
 for title,url in items:
  t(43,y+10,title,9,'Helvetica-Bold',green);c.linkURL(url,(43,H-y-13,43+c.stringWidth(title,'Helvetica-Bold',9),H-y+1));y+=15
pg(1,'The S1 serial CPU module')
p('Rev A implements the S1 v0.1 instruction set with 5 V logic, four parallel EEPROMs and a private scratch SRAM. The host supplies power, program ROM and system RAM. Each bus access moves a full byte. Internally, the sequencer computes and moves one bit at a time.')
h('Mechanical and electrical interface')
table(['PROPERTY','DESIGN VALUE'],[('Power','Regulated 5.0 V, design range 4.75 to 5.25 V, common ground.'),('Clock','1.000 MHz quartz oscillator on board. Four master periods per microstep.'),('Host address / data','16 address outputs, eight bidirectional data lines, 64 KiB flat address space.'),('Memory interface','Active-low RD and WR strobes, read/write direction and opcode-fetch indication.'),('Headers','Two bottom-mounted 1 x 20 strips. Pitch 2.54 mm, row centers 15.24 mm.'),('Board','200 x 145 mm body and 25 x 60 mm plug-in tongue. Overall 200 x 205 mm.'),('Mounting','Four 3.2 mm holes in the main body for M3 standoffs.'),('Logic and storage','U1-U26 and X1. Includes 20 packages of 74HCT logic, including three SOIC latches.')],[126,400],fs=9)
p('Insert the tongue across the breadboard center channel at one end, with the main board extending past the end. Fit narrow round male contact strips suitable for your breadboard, and set four standoffs to its installed height. The standoffs carry the body and the DIP sockets. Pin numbering in this guide is viewed from above.')
h('Power budget and limits')
p('Allow 350 mA for first-pass module budgeting and use a current-limited 5 V supply capable of at least 500 mA for the module. Add host RAM, ROM and peripherals to that budget separately. These are design allowances. Measure the assembled current. Use both power contacts and several ground contacts. Each active package has a 100 nF ceramic bypass and C28 provides 47 µF at the host end.')
p('Host control inputs use HCT-level thresholds (low up to 0.8 V, high from 2.0 V). The S1 drives 5 V signals. Use 5 V-compatible host parts or level translation. Keep breadboard wiring short, initially with one memory device driving a data line at a time.')
h('Revision status')
p('The CAD and control-store images describe an engineering prototype. The instruction tests compare final registers, flags and ordered memory traffic against the S1 emulator. Board timing, electrical loading, current and mechanical fit still need measurement on an assembled sample.')
end()
pg(2,'Breadboard pinout')
p('J1 is the left strip and J2 the right strip with the component side up and the tongue pointing toward you. Row 1 is nearest the large board body. DIP-style numbers run down J1 (1-20), then up J2 (21-40). Active-low signals carry the suffix _n in KiCad and a slash here.')
def friendly(s):return '/'+s[:-2] if s.endswith('_n') else s
rows=[(str(i+1),str(i+1),friendly(left[i]),friendly(right[i]),str(40-i)) for i in range(20)]
table(['ROW','J1 DIP PIN','J1 SIGNAL','J2 SIGNAL','J2 DIP PIN'],rows,[61,92,134,126,113],step=16,fs=9)
h('Signal directions')
p('<b>A0-A15</b> are always module outputs. Ignore changing address values while the strobes are inactive. <b>D0-D7</b> are inputs during reads and are driven by U12 only for writes. The host releases D0-D7 outside a selected read. Weak 47 kOhm pull-downs define idle data.')
p('<b>/RD, /WR, RW, SYNC, PHI1 and PHI2</b> are outputs. RW is low during the write envelope and high otherwise. SYNC identifies a real opcode fetch during its read window. Internal bit operations do not generate host memory reads or writes.')
p('<b>/RESET</b> is a pulled-up, open-drain reset node shared by U26 and the pushbutton. An external open-drain output may pull it low. <b>/IRQ</b> is a pulled-up, active-low level input. <b>EXTCLK</b> accepts a clean 0-5 V source with JP1 in EXT. Power down to move the jumper.')
end()
pg(3,'Clock and memory timing')
p('X1 is an ECS-100AX-010 1 MHz, 5 V oscillator. JP1 pins 1-2 select X1. Pins 2-3 select EXTCLK. The two flip-flops in U15 form a four-state Johnson divider. This gives the module its own timebase and gives peripherals timing outputs, following the original 6502 clock-generator idea.')
table(['QA QB','DURATION AT 1 MHz','ACTION'],[('00','1 µs','PHI1 high. New microstate selected. ROM and address decode settle.'),('10','1 µs','Read strobe or write-data drive begins when commanded.'),('11','1 µs','PHI2 high. Capture read data on entry. Assert /WR for a write.'),('01','1 µs','Release memory strobes. Continue driving write data through this state.')],[63,132,331],step=24,fs=9)
p('Returning to 00 clocks U5/U6 and the one-bit condition latch from the previous microinstruction. PHI1 and PHI2 each repeat at 250 kHz and are each high for one nominal master period. They are separated by a full master period. At reset PHI1 is parked high and host strobes are inactive.')
h('Host-side timing budget')
p('At 1 MHz, a read device gets nominally 1 µs from /RD assertion to the capture clock and approximately another 1 µs before /RD releases. A write has nominally 1 µs of data setup before /WR, a 1 µs low pulse, and 1 µs of hold after release. Output and gate propagation delays alter these edge spacings. These figures are a design target rather than measured pin guarantees.')
p('Use asynchronous RAM and ROM with access times at or below 150 ns for first bring-up. Aim for valid read data within 500 ns of /RD falling and keep it stable until /RD rises. Reserve the remaining margin for gates, wiring, skew and input setup. No READY or cycle-stretch input is fitted. Select a slower external master for slower peripherals.')
h('Instruction timing on this board')
p('Microcode writes address and data latches bit by bit, then issues one external transfer. Conditional carry propagation makes some instruction times data-dependent. The reference emulator’s S1-R1 cycle table applies to the parallel architecture model.')
table(['WORKLOAD','MICROSTEPS','MASTER CLOCKS','AT 1 MHz'],[('Reset to first boundary','403','1,612','1.612 ms'),('16-byte copy with setup','13,139','52,556','52.556 ms')],[190,109,121,106])
p('The copy uses the exact 12 instruction bytes from the S1 manual at $8000, source $2000, destination $3000 and source data $00-$0F. Reset and IRQ service are excluded from the copy total. The counts come from the four delivered ROM images.')
end()
pg(4,'Datapath and control store')
p('U5/U6 hold a 14-bit microstate. U16 holds the one-bit test result T. Together they select a 32-bit control word in four 32 KiB EEPROMs. Their contents implement S1 arithmetic, branches, pointers and exception entry. No host processor executes the S1 program.')
table(['PACKAGE','PROGRAM EACH EEPROM WITH','OUTPUT BITS'],[('U1','rom/U1.bin','Next state bits 7..0'),('U2','rom/U2.bin','Next state 13..8 and two-bit test-source select'),('U3','rom/U3.bin','Private scratch bit address or latch bit index'),('U4','rom/U4.bin','Three-bit command and one-bit literal')],[75,220,231])
p('EEPROM address bits 13..0 hold the microstate and bit 14 holds T. Both T banks can specify different destinations and literals. Selecting one input bit, branching on its value and writing the selected literal implements serial Boolean operations and ripple-carry addition. The compiler currently uses 10,031 distinct microstates.')
h('The two memory spaces')
p('U7, a CY62256NLL-70PXC SRAM, holds private CPU state. Its low eight address inputs select one of 256 scratch bits stored on DQ0. Other address inputs are tied low. A, B, C, D, the pointers, PC, SP, flags and intermediate operands live here. External RAM remains entirely available to S1 software.')
p('U8/U9 assemble the host address and U10 assembles write data. U11 captures a whole external byte on a read. U13 selects individual bits of that captured byte during subsequent internal operations. This single capture is essential for memory-mapped input registers that clear on read. U12 is the external data-bus driver.')
h('Reset, IRQ and traps')
p('U26 supervises supply voltage. U18 releases reset synchronously after two master-clock edges. Reset clears scratch state, initializes SP to $0200 and reads the reset vector from $FFFC/$FFFD, low byte first. The IRQ input passes through two synchronizer stages and is sampled at instruction boundaries when IE is set.')
p('IRQ pushes the next PC high, PC low and old P, clears IE and reads the vector at $FFFE. BRK and illegal encodings use $FFFA. BRK saves the following PC. An illegal encoding saves the opcode address. RTI restores the saved P and PC. An invalid indexed descriptor traps before reading its displacement.')
h('Reference components')
links([('MOS MCS6500 hardware manual, clock generator','https://mirrors.apple2.org.za/ftp.apple.asimov.net/documentation/hardware/processors/6502_Mostek.pdf'),('ECS oscillator specification','https://ecsxtal.com/products/oscillators/through-hole-oscillators/ecs-100ax-010/'),('Microchip AT28C256 control EEPROM','https://www.microchip.com/en-us/product/at28c256'),('Infineon CY62256N private SRAM','https://www.infineon.com/assets/row/public/documents/10/49/infineon-cy62256n-256-kbit-32-k-8-static-ram-datasheet-en.pdf'),('Microchip MCP121 supervisor and TO-92 pinout','https://ww1.microchip.com/downloads/en/DeviceDoc/20001906D.pdf')])
end()
pg(5,'Build and bring up the host')
h('Program ROM and system RAM')
p('Place an AS6C62256-55PCN SRAM at $0000-$7FFF and an AT28C256-15PU EEPROM at $8000-$FFFF on the host. Connect CPU A0-A14 and D0-D7 in parallel to both chips. Connect A15 directly to the SRAM /CE and through a 5 V HCT inverter to ROM /CE. Connect /RD to both /OE inputs and /WR to SRAM /WE. Tie ROM /WE high. Power and bypass both memory chips and the inverter locally.')
p('Program the four module EEPROMs with their individually named images. Program the <b>external</b> ROM with rom/host-bringup.bin. Each file is exactly 32,768 bytes and begins at programmer offset zero. The external image maps offset $0000 to address $8000. Build the hardware without applying power to blank or unverified control ROMs.')
h('First power and bus check')
p('<b>1.</b> Inspect orientation, polarized C28, header direction and the 5 V-to-ground resistance. Set JP1 to INT and connect the host memory before execution. Use an independent ground lead for the scope or logic analyzer.')
p('<b>2.</b> Apply regulated 5 V. Verify X1 at 1 MHz and PHI1/PHI2 at 250 kHz. Check that reset holds the read and write strobes high. On release, expect reads at $FFFC and $FFFD, then an opcode fetch at $8000 with SYNC asserted.')
p('<b>3.</b> The test writes $00-$0F to $0200-$020F, reads the bytes back and writes $A5 to $6000 for success or $5A for failure. Trigger on /WR rising with address $6000. A running success loop then fetches a BRA at $8020.')
p('<b>4.</b> Confirm write-data setup and hold on the real breadboard and inspect read-data settling at U11 CLK. Record supply current with and without the host. For controlled stepping, select an external debounced clock generator with power off and supply four edges per complete microstep.')
h('Running an open-source BASIC')
p('The S1 can run a native BASIC interpreter with the present instructions. Microsoft’s MIT-licensed 6502 BASIC v1.1 is a period-appropriate source. Translate the assembly, adapt zero-page scratch and the hardware stack conventions, and supply console input/output routines. In particular, S1 LD preserves Z and N, and S1 CALL saves the exact next PC. Software routines can implement multiply, divide and floating point.')
p('For an interactive prompt, add a memory-mapped serial interface on the host. Give its registers their own decode window and exclude that window from RAM or ROM chip select. Adam Dunkels’ uBASIC is a smaller, non-interactive starting point in C. Running that source directly requires an S1 C backend or translating its interpreter into S1 assembly.')
links([('Microsoft BASIC for the 6502, source and license','https://github.com/microsoft/BASIC-M6502'),('Adam Dunkels uBASIC interpreter','https://github.com/adamdunkels/ubasic')])
end();c.save()
