import os,sys
from pathlib import Path
import pcbnew as k
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'design'))
from hardware import *
from uuid import uuid5,NAMESPACE_URL
def uid(s):return str(uuid5(NAMESPACE_URL,'https://s1.invalid/logic/'+s))
def pt(x,y):return k.VECTOR2I(round(x*1e6),round(y*1e6))
b=k.BOARD();b.SetCopperLayerCount(2);b.GetDesignSettings().m_BoardThickness=1600000
nets={n:k.NETINFO_ITEM(b,n) for n in sorted({n for p in parts.values() for n in p['pins'].values() if n})}
for n in nets.values():b.Add(n)
def place(ref,value,foot,x,y,pins):
    lib,name=foot.split(':');f=k.FootprintLoad(str(Path(os.environ['KICAD9_FOOTPRINT_DIR'])/(lib+'.pretty')),name)
    assert f,(ref,foot)
    f.SetFPID(k.LIB_ID(lib,name));f.SetReference(ref);f.SetValue(value);f.SetPosition(pt(x,y))
    if ref.startswith('H'):f.Reference().SetVisible(False);f.SetAttributes(f.GetAttributes()|k.FP_BOARD_ONLY)
    if pins:
        path=k.KIID_PATH('/'+uid(ref));f.SetPath(path)
    # Reference text stays visible, physical strips are fitted from underside.
    a=f.Reference();a.SetTextSize(pt(.85,.85));a.SetTextThickness(135000)
    pads=set()
    for d in f.Pads():
        if d.GetNumber():
            i=int(d.GetNumber());pads.add(i)
            if pins.get(i):d.SetNet(nets[pins[i]])
    assert set(pins)<=pads,(ref,pads,pins)
    b.Add(f)
for ref,p in parts.items():place(ref,p['value'],p['foot'],p['x'],p['y'],p['pins'])
for i,(x,y) in enumerate(holes):place('H'+str(i+1),'M3 SUPPORT','MountingHole:MountingHole_3.2mm_M3',x,y,{})
for (x,y),(xx,yy) in zip(outline,outline[1:]+outline[:1]):
    ln=k.PCB_SHAPE(b);ln.SetShape(k.SHAPE_T_SEGMENT);ln.SetStart(pt(x,y));ln.SetEnd(pt(xx,yy));ln.SetLayer(k.Edge_Cuts);ln.SetWidth(50000);b.Add(ln)
def label(s,x,y,size=1.2):
    t=k.PCB_TEXT(b);t.SetText(s);t.SetTextSize(pt(size,size));t.SetTextThickness(int(size*150000));t.SetLayer(k.F_SilkS);t.SetPosition(pt(x,y));b.Add(t)
for text,x,y,size in [('S1 / SERIAL CPU',79,132,3),('REV A   |   5 V   |   1 MHz MASTER',79,138,1.15),('CONTROL STORE   U1  U2  U3  U4',54,6,1),('INT  1-2',26,82,1),('EXT  2-3',26,85,1),('ROUND PINS BELOW',164.5,147,1)]:label(text,x,y,size)
for i in range(20):
    for x,s in [(161.2,left[i]),(168.2,right[i])]:
        label(s.replace('_n','/').replace('+5V','5V'),x,153+i*2.54,.85)
out=Path('placed.kicad_pcb');k.SaveBoard(str(out),b)
print('DSN',k.ExportSpecctraDSN(b,'s1.dsn'))
