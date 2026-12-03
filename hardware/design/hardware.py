"""Single-source physical pin and placement definition. Coordinates in mm."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
parts={}
G='GND';V='+5V'
def part(ref,value,foot,x,y,pins,names=None):
    parts[ref]=dict(value=value,foot=foot,x=x,y=y,pins={i+1:n for i,n in enumerate(pins)} if isinstance(pins,list) else pins,names=names or {})
def dip(ref,value,count,x,y,pins,wide=False):
    w='15.24' if wide else '7.62'
    part(ref,value,f'Package_DIP:DIP-{count}_W{w}mm',x,y,pins)
def series(s,n):return [f'{s}{i}' for i in range(n)]
state=series('uA',14)+['T'];nxt=series('NEXT',14)
ba=series('BIT',8); cmd=series('CMD',3); host=series('D',8); ad=series('A',16); dataout=series('OUT',8)
def mempins(a,d,oe,we):
    return [a[14],a[12],a[7],a[6],a[5],a[4],a[3],a[2],a[1],a[0],d[0],d[1],d[2],G,d[3],d[4],d[5],d[6],d[7],G,a[10],oe,a[11],a[9],a[8],a[13],we,V]
for i,bus in enumerate([nxt[:8],nxt[8:]+['SRC0','SRC1'],ba,cmd+['LITERAL']+[None]*4]):
    dip('U'+str(i+1),'AT28C256-15PU',28,12+28*i,15,mempins(state,bus,G,V),True)
def d273(d,q):return ['RUN',q[0],d[0],d[1],q[1],q[2],d[2],d[3],q[3],G,'uCLK',q[4],d[4],d[5],q[5],q[6],d[6],d[7],q[7],V]
dip('U5','SN74HCT273N',20,128,15,d273(nxt[:8],state[:8]))
dip('U6','SN74HCT273N',20,147,15,d273(nxt[8:]+[G,G],state[8:14]+[None,None]))
scratch=['SCR_D']+series('UNUSED_D',7)
dip('U7','CY62256NLL-70PXC',28,169,15,mempins(ba+[G]*7,scratch,'SCR_OE_n','SCR_WE_n'),True)
def latch259(out,en):return [*ba[:3],*out[:4],G,*out[4:],'LITERAL',en,V,V]
for ref,out,en,x in [('U8',ad[:8],'AL_LE_n',145),('U9',ad[8:],'AH_LE_n',162),('U10',dataout,'DO_LE_n',177)]:
    part(ref,'74HCT259D','Package_SO:SOIC-16_3.9x9.9mm_P1.27mm',x,111,latch259(out,en))
dip('U11','SN74HCT574N',20,162,73,[G,*host,G,'CAPTURE',*reversed(series('IN',8)),V])
dip('U12','SN74HCT245N',20,180,79,[V,*dataout,G,*reversed(host),'RW',V])
di=series('IN',8)
dip('U13','CD74HCT151E',16,129,65,[di[3],di[2],di[1],di[0],'HOSTBIT',None,G,G,ba[2],ba[1],ba[0],di[7],di[6],di[5],di[4],V])
dip('U14','CD74HCT153E',16,146,48,[G,'SRC1',G,'IRQ_SYNC_n','HOSTBIT','SCR_D','T_NEXT',G,None,G,G,G,G,'SRC0',V,V])
def dual(l,r):return [*l[:6],G,r[5],r[4],r[3],r[2],r[1],r[0],V]
dip('U15','SN74HCT74N',14,35,72,dual(['RUN','uCLK','MASTER',V,'QA','QA_n'],['RUN','QA','MASTER',V,'QB','uCLK']))
dip('U16','SN74HCT74N',14,105,64,dual(['RUN','T_NEXT','uCLK',V,'T',None],[V,G,G,V,None,None]))
dip('U17','SN74HCT74N',14,86,93,dual([V,'IRQ_n','MASTER','RUN','IRQ_META_n',None],[V,'IRQ_META_n','MASTER','RUN','IRQ_SYNC_n',None]))
dip('U18','SN74HCT74N',14,15,97,dual(['RESET_n',V,'MASTER',V,'RST_META',None],['RESET_n','RST_META','MASTER',V,'RUN',None]))
dip('U19','SN74HCT138N',16,68,57,[*cmd,G,G,'RUN','C7_n',G,'C6_n','C5_n','C4_n','C3_n','C2_n','C1_n',None,V])
def gates(ref,partname,x,y,triples):
    a,b,c,d=triples
    dip(ref,partname,14,x,y,[*a,*b,G,c[2],c[0],c[1],d[2],d[0],d[1],V])
gates('U20','SN74HCT08N',56,91,[('QA','QB','PHI2'),('QA_n','uCLK','PHI1'),('RDCMD','PHI2','CAPTURE'),('FETCHCMD','QA','SYNC')])
gates('U21','SN74HCT00N',82,61,[('C5_n','C7_n','RDCMD'),('RDCMD','QA','RD_n'),(G,G,None),(G,G,None)])
gates('U22','SN74HCT32N',105,95,[('C6_n','PHI2_n','WR_n'),('C6_n','PHI1','RW'),('C1_n','PHI2_n','SCR_WE_n'),('C1_n','PHI1','SCR_DRIVE_n')])
gates('U23','SN74HCT32N',125,99,[('C2_n','PHI2_n','AL_LE_n'),('C3_n','PHI2_n','AH_LE_n'),('C4_n','PHI2_n','DO_LE_n'),(G,G,None)])
dip('U24','SN74HCT04N',14,51,58,['PHI2','PHI2_n','C1_n','SCR_OE_n','C7_n','FETCHCMD',G,None,G,None,G,None,G,V])
dip('U25','SN74HCT125N',14,182,56,['SCR_DRIVE_n','LITERAL','SCR_D',V,G,None,G,None,G,V,None,G,V,V])
part('U26','MCP121-450E/TO','Package_TO_SOT_THT:TO-92_Inline_Wide',10,118,['RESET_n',V,G])
part('X1','ECS-100AX-010','Oscillator:Oscillator_DIP-14',12,65,{1:None,7:G,8:'XO_1MHz',14:V})
part('JP1','INT / EXT clock select','Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',11,87,['XO_1MHz','MASTER','EXTCLK'])
part('SW1','Reset (normally open)','Button_Switch_THT:SW_PUSH_6mm',32,117,['RESET_n',G])
# Use two independent 1x20 strips on the solder side. J2 counting matches its
# printed row (top to bottom). The datasheet also gives DIP-style pin numbers.
left=[G,V,*ad,G,G];right=[G,V,*reversed(host),'SYNC','RW','WR_n','RD_n','PHI2','PHI1','EXTCLK','IRQ_n','RESET_n',G]
for ref,x,pins in [('J1',157,left),('J2',172.24,right)]:
    part(ref,'1x20 bottom-facing round male pins','Connector_PinHeader_2.54mm:PinHeader_1x20_P2.54mm_Vertical',x,153,pins)
for i,(net,ret,x,y,res) in enumerate([('RESET_n',V,16,127,'10k'),('IRQ_n',V,89,123,'10k'),('EXTCLK',G,16,137,'47k'),('MASTER',G,41,103,'47k')]):
    part(f'R{i+1}',res,'Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal',x,y,[net,ret])
part('RN1','47k x8 bussed SIP','Resistor_THT:R_Array_SIP9',153,127,[G,*host])
part('RN2','47k x8 bussed SIP','Resistor_THT:R_Array_SIP9',162,8,[G,*scratch[1:],'SCR_D'])
for i,(ref,p) in enumerate(list(parts.items())):
    if not (ref.startswith('U') or ref=='X1'):continue
    if ref=='U10':xx,yy=p['x']+7,p['y']-1
    elif ref=='U12':xx,yy=p['x']+10,p['y']-2
    elif ref in ['U8','U9']:xx,yy=p['x']+4,p['y']-7
    elif ref=='U26':xx,yy=p['x']-2,p['y']-6
    elif ref=='X1':xx,yy=p['x'],p['y']-13
    else:xx,yy=p['x']+(15.24 if '15.24mm' in p['foot'] else 7.62),p['y']-4
    part('C'+str(i+1),'100nF X7R','Capacitor_THT:C_Disc_D3.0mm_W1.6mm_P2.50mm',xx,yy,[V,G])
part('C28','47uF 10V','Capacitor_THT:CP_Radial_D6.3mm_P2.50mm',183,132,[V,G])
outline=[(0,0),(200,0),(200,145),(177,145),(177,205),(152,205),(152,145),(0,145)]
holes=[(4,4),(196,4),(4,141),(196,141)]
if __name__=='__main__':
    print(len(parts),'electrical parts')
