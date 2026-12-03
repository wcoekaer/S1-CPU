"""Generate four AT28C256 control-store images for the S1 serial datapath.
Functions compose microprograms backward: 'end' is the successor state.
Each control-store address is T:state[13:0]. T is sampled on the state edge.
"""
from pathlib import Path
import json

IDLE, STORE, ADDRL, ADDRH, DOUT, READ, WRITE, FETCH = range(8)
RAM, INPUT, IRQ_N, ZERO = range(4)
A,B,C,D,XL,XH,YL,YH,SL,SH,PL,PH,P,IR,O1,O2,L,R,OUT,EL,EH,IPL,IPH,TMP,WORK=range(25)
CY,Z,N,V,IE = [8*P+i for i in range(5)]
CARRY=8*WORK
states=[None]
intern={}
labels={}
def op(n,cmd=IDLE,addr=0,value=0,src=RAM): return (n,cmd,addr,value,src)
def node(z,o=None):
    pair=(z,o if o is not None else z)
    if pair not in intern:
        intern[pair]=len(states); states.append(pair)
    return intern[pair]
def action(end,cmd=IDLE,addr=0,value=0,src=RAM): return node(op(end,cmd,addr,value,src))
def put(bit,value,end): return action(end,STORE,bit,value)
def get(bit,end,src=RAM): return action(end,addr=bit,src=src)
def test(bit,yes,no,src=RAM):
    if yes==no: return yes
    return get(bit,node(op(no),op(yes)),src)
def copybit(dst,src,end): return get(src,node(op(end,STORE,dst,0),op(end,STORE,dst,1)))
def bitspan(b,size=8): return list(range(b*8,b*8+size))
def lit(b,value,end,size=8):
    for i in reversed(range(size)): end=put(8*b+i,(value>>i)&1,end)
    return end
def cp(dst,src,end,size=8):
    if src==dst: return end
    for i in reversed(range(size)): end=copybit(8*dst+i,8*src+i,end)
    return end
def change(b,width,direction,end):
    """Ripple increment/decrement. Stop as soon as carry/borrow clears."""
    more=end
    for bit in reversed(bitspan(b,width)):
        more=get(bit,node(op(more if direction<0 else end,STORE,bit,1),
                          op(end if direction<0 else more,STORE,bit,0)))
    return more
def choose(bits,entries):
    if len(set(entries))==1: return entries[0]
    mid=len(entries)//2
    return test(bits[-1],choose(bits[:-1],entries[mid:]),choose(bits[:-1],entries[:mid]))
def stagebyte(b,cmd,end):
    for i in reversed(range(8)):
        end=get(8*b+i,node(op(end,cmd,i,0),op(end,cmd,i,1)))
    return end
def inputbyte(b,end):
    for i in reversed(range(8)):
        end=get(i,node(op(end,STORE,8*b+i,0),op(end,STORE,8*b+i,1)),INPUT)
    return end
def addr(b,end): return stagebyte(b,ADDRL,stagebyte(b+1,ADDRH,end))
def read(ptr,b,end,kind=READ): return addr(ptr,action(inputbyte(b,end),kind))
def write(ptr,b,end): return addr(ptr,stagebyte(b,DOUT,action(end,WRITE)))
def fetch(b,end,kind=READ): return read(PL,b,change(PL,16,1,end),kind)
def push(b,end): return change(SL,16,-1,write(SL,b,end))
def pop(b,end): return read(SL,b,change(SL,16,1,end))
def vector(base,end):
    return lit(EL,base,read(EL,PL,lit(EL,base+1,read(EL,PH,end),16)),16)
def readop(r,end):return cp(L,R,cp(R,r,end))
def checked_byte(b,values,fault='illegal'):
    entries=[values.get(i,fault) for i in range(256)]
    return choose(bitspan(b),entries)
def nz(b,end):
    end=copybit(N,8*b+7,end); zero=put(Z,1,end); nonzero=put(Z,0,end)
    for bit in bitspan(b): zero=test(bit,nonzero,zero)
    return zero
def calc_add(sub,end,*,left=L,right=R,out=OUT,width=8,flags=True):
    for i in reversed(range(width)):
        paths=[]
        for n in range(8):
            a=n&1; b=((n>>1)&1)^sub; cin=n>>2; total=a+b+cin; cout=total>>1
            nxt=end
            if flags and i==width-1: nxt=put(CY,cout,put(V,cin^cout,nxt))
            else: nxt=put(CARRY,cout,nxt)
            paths.append(put(8*out+i,total&1,nxt))
        end=choose([8*left+i,8*right+i,CARRY],paths)
    return end
def logic(kind,end):
    for i in reversed(range(8)):
        paths=[put(8*OUT+i,{'and':a&b,'or':a|b,'xor':a^b}[kind],end)
               for b in range(2) for a in range(2)]
        end=choose([8*L+i,8*R+i],paths)
    return end
def relative(base,offset,dst,end):
    # EL:EH <- signed offset, using TMP:WORK? Use two dedicated work bytes.
    off=25
    calc=put(CARRY,0,calc_add(False,end,left=base,right=off,out=dst,width=16,flags=False))
    return cp(off,offset,test(8*offset+7,lit(off+1,255,calc),lit(off+1,0,calc)))
def status_restore(end):
    for i in (5,6,7):end=put(8*P+i,0,end)
    return end

boundary='boundary'
def enter(saved,vec):
    return push(saved+1,push(saved,push(P,put(IE,0,vector(vec,boundary)))))
labels.update(irq=enter(PL,0xfffe),illegal=enter(IPL,0xfffa))
labels['boundary']=test(IE,test(0,'fetch','irq',IRQ_N),'fetch')
labels['fetch']=cp(IPL,PL,fetch(IR,'length',FETCH),16)
labels['boot']=lit(0,0,lit(SL,0x0200,vector(0xfffc,boundary),16),size=256)
states[0]=(op('boot'),op('boot'))

storelo=choose(bitspan(IR)[:2],[cp(i,OUT,boundary) for i in range(4)])
storehi=choose(bitspan(IR)[2:4],[cp(i,OUT,boundary) for i in range(4)])
regwrite=test(8*IR+7,storelo,storehi)
alu=[]
for fn in ['mov','add','adc','sub','sbc','and','or','xor','cmp']:
    if fn=='mov': e=cp(OUT,R,regwrite)
    elif fn in ('and','or','xor'): e=logic(fn,nz(OUT,regwrite))
    else:
        sub=fn in ('sub','sbc','cmp')
        e=calc_add(sub,nz(OUT,boundary if fn=='cmp' else regwrite))
        e=copybit(CARRY,CY,e) if fn in ('adc','sbc') else put(CARRY,int(sub),e)
    alu.append(e)
lowreg=choose(bitspan(IR)[:2],[cp(R,i,'loadleft') for i in range(4)])
labels['loadleft']=choose(bitspan(IR)[2:4],[cp(L,i,'dispatch') for i in range(4)])
entries=[None]*256
for code in range(0x90):entries[code]=alu[code>>4]
for code in range(0x90,0xa0):
    group=(code>>2)&3
    entries[code]=cp(code&3,O1,boundary) if group==0 else readop(O1,alu[[0,1,8,5][group]])
def memop(code,base,end):
    return write(base,code&3,end) if code&4 else read(base,code&3,end)
for code in range(0xa0,0xb0):
    e=memop(code,EL,boundary)
    entries[code]=cp(EL,O1,cp(EH,O2,e) if code&8 else lit(EH,0,e))
for code in range(0xb0,0xd0):
    base=YL if code&8 else XL
    entries[code]=memop(code,base,change(base,16,1,boundary) if code>=0xc0 else boundary)
for code in range(0xd0,0xe0):
    b=code&3; right=bool(code&4);rot=bool(code&8)
    e=copybit(CY,8*b+(0 if right else 7),nz(OUT,cp(b,OUT,boundary)))
    for i in reversed(range(8)):
        j=i+(1 if right else -1)
        e=copybit(8*OUT+i,8*b+j,e) if 0<=j<8 else (copybit(8*OUT+i,CY,e) if rot else put(8*OUT+i,0,e))
    entries[code]=e
rel=relative(PL,O1,PL,boundary)
for c in range(8):
    flag=[Z,CY,N,V][c>>1]; entries[0xe0+c]=test(flag,boundary,rel) if c&1 else test(flag,rel,boundary)
entries[0xe8:0xec]=[rel,cp(PL,O1,boundary,16),push(PH,push(PL,cp(PL,O1,boundary,16))),pop(PL,pop(PH,boundary))]
for b in range(4):
    nonzero=boundary
    for bit in bitspan(b):nonzero=test(bit,rel,nonzero)
    entries[0xec+b]=change(b,8,-1,nonzero)
entries[0xf0:0xf4]=[cp(XL,O1,boundary,16),cp(YL,O1,boundary,16),relative(XL,O1,XL,boundary),relative(YL,O1,YL,boundary)]
# Word pairs AB/CD are high-byte first in the scratch register file.
words=[(B,A),(D,C),(XL,XH),(YL,YH),(SL,SH)]
entries[0xf4]=checked_byte(O1,{d*16+s:cp(dl,sl,cp(dh,sh,boundary))
    for d,(dl,dh) in enumerate(words) for s,(sl,sh) in enumerate(words)})
for popmode in [False,True]:
    choices={}
    for i,b in enumerate([A,B,C,D,XL,YL,P]):
        if i in (4,5): e=pop(b,pop(b+1,boundary)) if popmode else push(b+1,push(b,boundary))
        else: e=pop(b,status_restore(boundary) if b==P else boundary) if popmode else push(b,boundary)
        choices[i]=e
    entries[0xf5+popmode]=checked_byte(O1,choices)
entries[0xf7]=checked_byte(O1,{i:cp(PL,lo,cp(PH,hi,boundary)) for i,(lo,hi) in enumerate(words)})
entries[0xf8:0xfe]=[put(IE,1,boundary),put(IE,0,boundary),pop(P,status_restore(pop(PL,pop(PH,boundary)))),enter(PL,0xfffa),put(CY,0,boundary),put(CY,1,boundary)]
labels['index_transfer']=test(8*O1+4,choose(bitspan(O1)[:2],[write(EL,r,boundary) for r in range(4)]),choose(bitspan(O1)[:2],[read(EL,r,boundary) for r in range(4)]))
fe={}
for basecode,b in enumerate([XL,YL,SL]):
    for store in (0,1):
        for r in range(4):
            fe[store*16+basecode*4+r]=relative(b,O2,EL,'index_transfer')
entries[0xfe]=checked_byte(O1,fe);entries[0xff]='illegal'
labels['dispatch']=choose(bitspan(IR),entries)
labels['operand2']=fetch(O2,lowreg)
labels['desc']=checked_byte(O1,{d:'operand2' for d in fe})
length=[]
for code in range(256):
    if code<0x90 or 0xb0<=code<0xe0 or code in [0xeb,0xf8,0xf9,0xfa,0xfb,0xfc,0xfd,0xff]: e=lowreg
    elif code==0xfe: e=fetch(O1,'desc')
    elif 0xa8<=code<0xb0 or code in [0xe9,0xea,0xf0,0xf1]: e=fetch(O1,'operand2')
    else: e=fetch(O1,lowreg)
    length.append(e)
labels['length']=choose(bitspan(IR),length)
def resolve(n):
    while isinstance(n,str):n=labels[n]
    return n
def images():
    assert len(states)<=16384,len(states)
    out=[bytearray(32768) for _ in range(4)]
    for idx,pair in enumerate(states):
        for t,(n,cmd,addr,value,src) in enumerate(pair):
            loc=idx+t*16384;v=resolve(n)
            for img,data in zip(out,[v&255,(v>>8)|(src<<6),addr,cmd+(value<<3)]):img[loc]=data
    return out
if __name__=='__main__':
    folder=Path(__file__).resolve().parents[1]/'rom'
    for i,data in enumerate(images()): (folder/f'U{i+1}.bin').write_bytes(data)
    print(len(states),'microstates. Reset entry 0, instruction boundary',resolve(boundary))
