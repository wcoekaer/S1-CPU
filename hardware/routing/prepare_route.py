from pathlib import Path
import re
s=Path('s1.dsn').read_text()
s=re.sub(r'\(boundary\s*\(path pcb 0.*?\)\s*\)', '(boundary (rect pcb 0 -205000 200000 0))',s,flags=re.S)
blocks=[]
for layer in ['F.Cu','B.Cu']:
    for x,z in [(0,152250),(176750,200000)]:
        blocks.append(f'(keepout "" (rect {layer} {x} -205000 {z} -144750))')
s=s.replace('(resolution um 10)','(resolution um 1)').replace('(clearance 200)','(clearance 240)').replace('(clearance 50 (type smd_smd))','(clearance 220 (type smd_smd))')
s=s.replace('(via "Via[0-1]', '\n'.join(blocks)+'\n    (via "Via[0-1]',1)
# Through-hole plane connections are furnished by the KiCad plane fills.
for net,pin,cap in [('GND',8,2),('+5V',16,1)]:
    pts=' '.join(f'U{i}-{pin} C{i}-{cap}' for i in (8,9,10))
    if net=='+5V':pts+=' U8-15 U9-15 U10-15'
    s=re.sub(r'\(net '+re.escape(net)+r'\s+\(pins[^)]*\)\s*\)',f'(net {net} (pins {pts}))',s)

Path('two.dsn').write_text(s)
