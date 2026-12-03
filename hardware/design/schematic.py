"""Write editable KiCad schematic and its project-local symbol library."""
from hardware import *
from uuid import uuid5,NAMESPACE_URL
from xml.sax.saxutils import escape
import re
def uid(s):return str(uuid5(NAMESPACE_URL,'https://s1.invalid/logic/'+s))
def q(t):return json.dumps(str(t),ensure_ascii=False)
symnames={}
for i in range(1,5):symnames[f'U{i}']=mempins(series('A',15),series('D',8),'OE_n','WE_n')
symnames['U7']=mempins(series('A',15),series('DQ',8),'OE_n','WE_n')
for k in ['U1','U2','U3','U4','U7']:symnames[k][19]='CE_n'
for k in ['U5','U6']:symnames[k]=d273(series('D',8),series('Q',8));symnames[k][0]='CLR_n';symnames[k][10]='CLK'
for k in ['U8','U9','U10']:symnames[k]=['S0','S1','S2','Q0','Q1','Q2','Q3','GND','Q4','Q5','Q6','Q7','D','G_n','CLR_n','VCC']
symnames['U11']=['OE_n',*series('D',8),G,'CLK',*reversed(series('Q',8)),V]
symnames['U12']=['DIR',*series('A',8),G,*reversed(series('B',8)),'OE_n',V]
symnames['U13']=['I3','I2','I1','I0','Y','Y_n','G_n',G,'S2','S1','S0','I7','I6','I5','I4',V]
symnames['U14']=['G1_n','S1','1C3','1C2','1C1','1C0','1Y',G,'2Y','2C0','2C1','2C2','2C3','S0','G2_n',V]
for k in ['U15','U16','U17','U18']:symnames[k]=dual(['CLR1_n','D1','CLK1','PRE1_n','Q1','Q1_n'],['CLR2_n','D2','CLK2','PRE2_n','Q2','Q2_n'])
symnames['U19']=['A','B','C','G2A_n','G2B_n','G1','Y7_n',G,'Y6_n','Y5_n','Y4_n','Y3_n','Y2_n','Y1_n','Y0_n',V]
for k in ['U20','U21','U22','U23']:symnames[k]=['1A','1B','1Y','2A','2B','2Y',G,'3Y','3A','3B','4Y','4A','4B',V]
symnames['U24']=['1A','1Y','2A','2Y','3A','3Y',G,'4Y','4A','5Y','5A','6Y','6A',V]
symnames['U25']=['1OE_n','1A','1Y','2OE_n','2A','2Y',G,'3Y','3A','3OE_n','4Y','4A','4OE_n',V]
symnames['U26']=['RST_n','VDD','VSS']
symnames['X1']={1:'NC',7:'GND',8:'OUT',14:'VCC'}
symnames['JP1']=['INT','COMMON','EXT']
def effect(size=1.27,just='',hide=False):
    return '(effects (font (size %.3f %.3f)) %s %s)'%(size,size,'(justify '+just+')' if just else '','(hide yes)' if hide else '')
def prop(k,v,x,y,hide=False):
    return f'(property {q(k)} {q(v)} (at {x:.3f} {y:.3f} 0) {effect(1.27,hide=hide)})'
rootid=uid('root');lib=[];body=[];positions={}
groups=[('CONTROL STORE AND STATE REGISTER',['U1','U2','U3','U4','U5','U6','U7','U14','U16']),
('EXTERNAL ADDRESS AND DATA BUSES',['U8','U9','U10','U11','U12','U13','U25','RN1','RN2']),
('MICROCOMMAND DECODING AND BUS PHASES',['U19','U20','U21','U22','U23','U24','U15']),
('CLOCK RESET INTERRUPT AND HOST HEADERS',['X1','JP1','U26','SW1','U18','U17','J1','J2']),
('POWER BYPASS AND INPUT BIAS',[k for k in parts if k.startswith('R') and not k.startswith('RN')]+[k for k in parts if k.startswith('C')])]
# A0 arranged in bands. Small passives share narrower columns.
def text(t,x,y,size=2.2):
    body.append(f'(text {q(t)} (exclude_from_sim no) (at {x:.3f} {y:.3f} 0) {effect(size,"left")} (uuid {uid(t)}))')
text('S1 SERIAL CPU   /   REV A',30.48,20.32,5)
for j,(title,refs) in enumerate(groups):
    y=[38.1,165.1,292.1,419.1,558.8][j]
    text(title,30.48,y,2.6)
    cols=9 if j<4 else 12
    for i,r in enumerate(refs):
        positions[r]=(round((85.09 if j<4 else 58.42)+(i%cols)*(121.92 if j<4 else 92.71),2),round(y+(63.5 if j<4 else 25.4)+(i//cols)*34.29,2))
for ref,p in parts.items():
    pins=p['pins'];x,y=positions[ref];num=list(pins)
    pname=symnames.get(ref,{}); names=pname if isinstance(pname,dict) else dict(enumerate(pname,1))
    # Make pin bodies reflect their actual physical numbers, including nonconsecutive oscillator pads.
    half=(len(num)+1)//2;style='S_'+ref
    height=max(5.08,half*2.54);offset=(half-1)*1.27
    props=prop('Reference',re.sub(r'\d+$','',ref),0,height/2+5.08)+prop('Value',p['value'],0,height/2+2.54)+prop('Footprint',p['foot'],0,0,True)
    graphics=f'(rectangle (start -13.97 {height/2:.3f}) (end 13.97 {-height/2:.3f}) (stroke (width 0.25) (type default)) (fill (type background)))'
    pintext=[]
    for idx,i in enumerate(num):
        side=idx<half
        row=idx if side else len(num)-1-idx
        yy=offset-row*2.54;xx=-19.05 if side else 19.05
        name=names.get(i,str(i)); net=pins[i]
        if name==V:name='VCC'
        elif name==G:name='GND'
        power=(name in ['GND','VSS','VDD','VCC'])
        if ref=='J1' and i in (1,2):typ='power_out'
        elif not ref.startswith(('U','X')):typ='passive'
        elif net is None and name=='NC':typ='no_connect'
        elif power:typ='power_in'
        elif ref in ['U1','U2','U3','U4','U7'] and name.startswith(('D','DQ')):typ='bidirectional'
        elif (ref=='U12' and i not in (1,10,19,20)) or ref=='U26' and i==1:typ='bidirectional'
        elif ref in ['U8','U9','U10','U5','U6','U11','U15','U16','U17','U18'] and name.startswith('Q') or ref=='U19' and name.startswith('Y') or re.match(r'^\d?Y\d?_?n?$',name) or ref=='X1' and name=='OUT':typ='output'
        else:typ='input'
        pintext.append(f'(pin {typ} line (at {xx:.3f} {yy:.3f} {0 if side else 180}) (length 5.08) (name {q(name)} {effect(1)}) (number "{i}" {effect(1)}))')
        px=x+xx;py=y-yy
        if net:
            angle=180 if side else 0
            body.append(f'(global_label {q(net)} (shape passive) (at {px:.3f} {py:.3f} {angle}) {effect(.95,"right" if side else "left")} (uuid {uid(ref+str(i)+"l")}))')
        else:
            body.append(f'(no_connect (at {px:.3f} {py:.3f}) (uuid {uid(ref+str(i)+"nc")}))')
    lib.append(f'(symbol "S1:{style}" (pin_names (offset 1)) (in_bom yes) (on_board yes) {props} (symbol "{style}_0_1" {graphics}) (symbol "{style}_1_1" {" ".join(pintext)}))')
    body.append(f'(symbol (lib_id "S1:{style}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {uid(ref)}) '+prop('Reference',ref,x,y-height/2-5.08)+prop('Value',p['value'],x,y-height/2-2.54)+prop('Footprint',p['foot'],x,y,True)+f'(instances (project "S1-Serial-A" (path "/{rootid}" (reference "{ref}") (unit 1)))))')
(ROOT/'S1.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator kicad_symbol_editor) '+'\n'.join(x.replace('"S1:S_','"S_',1) for x in lib)+')')
(ROOT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "S1")(type "KiCad")(uri "${KIPRJMOD}/S1.kicad_sym")(options "")(descr "S1 serial CPU pin blocks")))'.replace('\\$','$'))
(ROOT/'S1-Serial-A.kicad_sch').write_text(f'(kicad_sch (version 20250114) (generator eeschema) (uuid {rootid}) (paper "A0") (title_block (title "S1 bit-serial processor module") (rev "A")) (lib_symbols '+'\n'.join(lib)+')\n'+'\n'.join(body)+')')
