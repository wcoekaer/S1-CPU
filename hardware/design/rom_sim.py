"""Microstep simulator: decode the four physical EEPROM images."""
from pathlib import Path
from microcode import resolve, boundary
class SerialS1:
    def __init__(self):
        root=Path(__file__).resolve().parents[1]/'rom'
        self.rom=[(root/f'U{i}.bin').read_bytes() for i in range(1,5)]
        self.bits=bytearray(256); self.mem=bytearray(65536); self.irq_n=1
        self.u=self.t=self.address=self.dout=self.din=self.ticks=0
        self.bus=[]
    def step(self):
        loc=(self.t<<14)|self.u
        lo,hi,addr,ctrl=[r[loc] for r in self.rom]
        cmd=ctrl&7;d=(ctrl>>3)&1;mask=1<<(addr&7)
        if cmd==1:self.bits[addr]=d
        elif cmd in (2,3):
            bit=mask if cmd==2 else mask<<8
            self.address=(self.address&~bit)|(bit if d else 0)
        elif cmd==4:self.dout=(self.dout&~mask)|(mask if d else 0)
        elif cmd in (5,7):
            self.din=self.mem[self.address];self.bus.append(('F' if cmd==7 else 'R',self.address,self.din))
        elif cmd==6:self.mem[self.address]=self.dout;self.bus.append(('W',self.address,self.dout))
        self.t=(self.bits[addr],int(bool(self.din&mask)),self.irq_n,0)[hi>>6]
        self.u=((hi&63)<<8)|lo;self.ticks+=1
    def instruction(self):
        start=self.ticks
        while True:
            self.step()
            if self.u==resolve(boundary):return self.ticks-start
            if self.ticks-start>20000:raise RuntimeError('Microprogram did not retire')
    def byte(self,index,value=None):
        if value is None:return sum(self.bits[8*index+j]<<j for j in range(8))
        for j in range(8):self.bits[8*index+j]=(value>>j)&1
    def architect(self):
        return [self.byte(i) for i in range(13)]
if __name__=='__main__':
    s=SerialS1();s.mem[0xfffc:0xfffe]=bytes([0,128]);s.mem[0x8000:0x800c]=bytes.fromhex('F0 00 20 F1 00 30 91 10 C0 CC ED FC')
    s.mem[0x2000:0x2010]=bytes(range(16));boot=s.instruction();counts=[]
    while s.byte(10)+256*s.byte(11)!=0x800c:counts.append(s.instruction())
    assert s.mem[0x3000:0x3010]==bytes(range(16))
    print('Reset',boot,'microsteps. Copy',sum(counts),'microsteps /',sum(counts)*4,'master clocks.',len(counts),'instructions. First six:',counts[:6])
