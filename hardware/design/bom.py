from pathlib import Path
from collections import defaultdict
import sys
from hardware import *
groups=defaultdict(list)
for r,p in parts.items():groups[(p['value'],p['foot'])].append(r)
with (ROOT/'BOM.txt').open('w') as f:
 print('S1 SERIAL LOGIC CPU  |  Rev A\nComponent values, fitted references and PCB land patterns\n',file=f)
 for (value,fp),refs in groups.items():
  print(f'{len(refs):2} x {value}\n     {", ".join(refs)}\n     {fp}\n',file=f)
 print('Mechanical: 4 x M3 insulated standoffs sized to assembled breadboard height.\nJ1/J2: two separate 1x20 male strips with 2.54 mm pitch and round breadboard contacts, fitted to the underside. Check the contact diameter and insertion depth against your breadboard.\nJP1: one 2.54 mm jumper shunt. U1-U4: four 28-pin, 15.24 mm row-spacing DIP sockets for the removable control EEPROMs. Other DIP sockets optional.\nHost: regulated 5 V supply, breadboard, host RAM, program EEPROM, address-select inverter and local bypass capacitors, as shown in the hardware guide.',file=f)
