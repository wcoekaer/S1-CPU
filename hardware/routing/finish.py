from pathlib import Path
import os,sys
import pcbnew as k
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'design'))
from hardware import *
def pt(x,y):return k.VECTOR2I(round(x*1e6),round(y*1e6))
out=ROOT/'S1-Serial-A.kicad_pcb'
import json
b=k.LoadBoard(str(Path(__file__).with_name('finalbase.kicad_pcb')))
four=os.getenv('S1_FOUR')=='1'
six=os.getenv('S1_SIX')=='1'
if four:b.SetCopperLayerCount(4)

assert k.ImportSpecctraSES(b,os.environ['S1_SESSION'])
b.SetCopperLayerCount(6 if six else 4)
if six and four:
    for tr in b.GetTracks():
        if not isinstance(tr,k.PCB_VIA) and tr.GetLayer() in (k.In1_Cu,k.In2_Cu):
            tr.SetLayer({k.In1_Cu:k.In2_Cu,k.In2_Cu:k.In3_Cu}[tr.GetLayer()])
pinmap=json.loads((ROOT/'checks/schematic-pins.json').read_text())
for f in b.GetFootprints():
    reference=f.GetReference()
    if reference=='U7':f.SetValue(parts['U7']['value'])
    for pad in f.Pads():
        n=pinmap.get(reference,{}).get(pad.GetNumber())
        if n and n.startswith('unconnected-'):
            net=b.FindNet(n)
            if not net:net=k.NETINFO_ITEM(b,n);b.Add(net)
            pad.SetNet(net)
for f in b.GetFootprints():
    if f.GetReference() in ('J1','J2'):
        prior={p.GetNumber():(p.GetPosition().x,p.GetPosition().y) for p in f.Pads()}
        f.Flip(f.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT)
        after={p.GetNumber():(p.GetPosition().x,p.GetPosition().y) for p in f.Pads()}
        assert prior==after

# Drop two pairs of coincident, open-ended router stubs at already connected vias.
for tr in list(b.GetTracks()):
    if not isinstance(tr,k.PCB_VIA) and any(tr.GetNetname()==n and (tr.GetStart()==pt(x,y) or tr.GetEnd()==pt(x,y)) and tr.GetLength()<1.3e6 for n,x,y in [('NEXT7',32.385,13.29),('PHI2',170.148,121.975)]):
        b.Remove(tr)
for layer,net in [(k.In1_Cu,G),(k.In4_Cu if six else k.In2_Cu,V),(k.F_Cu,G),(k.B_Cu,V)]:
    z=k.ZONE(b);z.SetLayer(layer);z.SetNet(b.FindNet(net));z.SetLocalClearance(230000);z.SetMinThickness(200000);z.SetThermalReliefGap(250000);z.SetThermalReliefSpokeWidth(350000)
    z.SetPadConnection(k.ZONE_CONNECTION_FULL)
    z.Outline().NewOutline()
    for x,y in outline:z.Outline().Append(pt(x,y))
    b.Add(z)
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(out),b)
