from pathlib import Path
from collections import Counter
from itertools import chain
from math import ceil
from functools import cache
r=Path(__file__).resolve().parents[1] / 'hardware' / 'rom'
roms=[(r/f'U{i}.bin').read_bytes() for i in range(1,5)]
words=[sum(b<<(8*i) for i,b in enumerate(row)) for row in zip(*roms)]
def count(order,verify=False):
    nodes=[('const',0),('const',1)]+[('input',i) for i in range(15)]
    @cache
    def emit(kind,a,b=None):
        idx=len(nodes)
        nodes.append((kind,a) if b is None else (kind,a,b))
        return idx
    def inv(a):
        if a in (0,1): return 1-a
        if nodes[a][0]=='inv': return nodes[a][1]
        return emit('inv',a)
    def nand(a,b):
        if not a or not b: return 1
        if a==1 or a==b: return inv(b)
        if b==1: return inv(a)
        if nodes[a]==('inv',b) or nodes[b]==('inv',a): return 1
        return emit('nand',min(a,b),max(a,b))
    def mux(sel,lo,hi):
        if lo==hi:return lo
        if (lo,hi)==(0,1): return sel
        if (lo,hi)==(1,0): return inv(sel)
        return nand(nand(sel,hi),nand(inv(sel),lo))
    addrs=[0]
    for bit in order:addrs += [a | (1<<bit) for a in addrs]
    out=[]
    for bit in range(28):
        vec=[(words[a]>>bit)&1 for a in addrs]
        for d in order:
            vec=[mux(d+2,vec[i],vec[i+1]) for i in range(0,len(vec),2)]
        out.append(vec[0])
    used=set()
    def keep(n):
        if n in used:return
        used.add(n)
        if nodes[n][0] in ('inv','nand'):
            for v in nodes[n][1:]:keep(v)
    for o in out:keep(o)
    ct=Counter(nodes[x][0] for x in used)
    if verify:
        mask=(1<<32768)-1
        # Each Python integer holds the value of one node for all 32,768 possible addresses.
        expected=lambda seq:int.from_bytes(bytes(sum(seq[j+k]<<k for k in range(8)) for j in range(0,len(seq),8)), 'little')
        vals={0:0,1:mask}
        for i in range(15):vals[2+i]=expected([(a>>i)&1 for a in range(32768)])
        for idx in sorted(used):
            n=nodes[idx]
            if n[0]=='inv': vals[idx]=mask^vals[n[1]]
            if n[0]=='nand': vals[idx]=mask^(vals[n[1]]&vals[n[2]])
        for b,o in enumerate(out):
            assert vals[o]==expected([(w>>b)&1 for w in words])
    return ct['nand']*4+ct['inv']*2,ct,order
orders=[list(range(15)),list(reversed(range(15))),[14,*range(14)],[14,*reversed(range(14))],[*reversed(range(14)),14]]
results=sorted((count(order) for order in orders), key=lambda row: row[0])
ct,gates,order=results[0]
assert count(order,True)[:2]==(ct,gates)
print('Exhaustive 32768 x 28 equivalence passed. Best network:',ct,gates,order)
print('Other costs:',[v for v,_,_ in results[1:]])
