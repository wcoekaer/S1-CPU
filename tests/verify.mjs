import {strict as assert} from 'node:assert';
import {CPU} from '../site/dist/s1-cpu.mjs';
let checks=0;
function eq(a,b,why) {checks++; assert.deepEqual(a,b,why);}
function setup(bytes=[], pc=0x0400) {
  const cpu=new CPU();
  bytes.forEach((v,i)=>cpu.mem[(pc+i)&65535]=v);
  cpu.mem[0xfffc]=pc&255; cpu.mem[0xfffd]=pc>>8;
  cpu.reset();
  return cpu;
}
const s8 = n => (n<<24)>>24;
const nz = n => ((n&255) === 0 ? 2:0) + ((n&128) ? 4:0);
function expectedALU(op,left,right,initial) {
  const carry=initial&1;
  const arithmetic=(l,r) => {
    switch(op) {
      case 1: return l+r; case 2: return l+r+carry;
      case 3: case 8: return l-r;
      case 4: return l-r-(1-carry);
    }
  };
  if(op===0) return [right,initial];
  if(op>=5 && op<=7) {
    const result=[left&right,left|right,left^right][op-5];
    return [result,(initial&25)|nz(result)];
  }
  const full=arithmetic(left,right), signed=arithmetic(s8(left),s8(right));
  const p=(initial & 16)|nz(full)|((op===1||op===2)?+(full>255):+(full>=0))
        | ((signed<-128 || signed>127)?8:0);
  return [op===8?left:full&255,p];
}
const examined=new Set();
function tick(cpu,trace) {
  const pc=cpu.pc, previous=cpu.cycles;
  const step=cpu.step();
  eq(step.pc,pc);
  eq(step.trace,trace);
  eq(step.cycles,trace.split(' ').length);
  eq(cpu.cycles,previous+step.cycles);
  eq(cpu.lastWrites,step.bus.filter(c=>c.phase==='W').map(c=>c.address));
  if(step.opcode!==null) examined.add(step.opcode);
  return step;
}
for(let op=0;op<9;op++) {
  const cpu=setup();
  for(let d=0;d<4;d++) for(let s=0;s<4;s++) {
    cpu.r.set([0x7f,0xab,0x80,0x01]);cpu.p=0x1f;
    const source=cpu.r[s], old=cpu.r[d], unchanged=Array.from(cpu.r);
    const [v,p]=expectedALU(op,old,source,cpu.p);unchanged[d]=v;
    cpu.mem[cpu.pc]=(op<<4)|(d<<2)|s;tick(cpu,'F I');
    eq(Array.from(cpu.r),unchanged);eq(cpu.p,p);
  }
  // Exercise every combination of source, destination and incoming carry.
  for(let carry=0;carry<=1;carry++)for(let a=0;a<256;a++)for(let b=0;b<256;b++) {
    const p=0x1e|carry;
    cpu.p=p; cpu.r[0]=a;cpu.r[1]=b;cpu.mem[cpu.pc]=(op<<4)|1;
    cpu.step();
    const [want,flags]=expectedALU(op,a,b,p);
    if(cpu.r[0]!==want || cpu.p!==flags) throw Error('ALU failure '+[op,a,b,carry,want,flags,cpu.r[0],cpu.p]);
    checks++;
  }
}
for(let opcode=0x90;opcode<0xa0;opcode++){
  const cpu=setup([opcode,0x80]), reg=opcode&3, group=(opcode-0x90)>>2;
  cpu.r[reg]=0x80;cpu.p=0x1f;
  tick(cpu,group===0?'F O':'F O I');
  const [v,p]=expectedALU([0,1,8,5][group],0x80,0x80,0x1f);
  eq(cpu.r[reg],v);eq(cpu.p,p);
}
for(let opcode=0xa0;opcode<0xd0;opcode++){
  // Quick load/store and stack offset simulations use unrelated code and data pages.
  const reg=opcode&3,store=Boolean(opcode&4), second=Boolean(opcode&8), flags=0x1d;
  const direct=opcode<0xb0,advance=opcode>=0xc0;
  const cpu=setup([opcode,0x92,0x28]);
  cpu.x=0xfff0;cpu.y=0xffff;cpu.p=flags;cpu.r[reg]=0x42;
  const addr=direct?(second?0x2892:0x0092):(second?cpu.y:cpu.x);
  const [x,y]=[cpu.x,cpu.y];
  cpu.mem[addr]=0x71;
  const transfer=store?'W':'R';
  const step=tick(cpu,direct?(second?'F O O ':'F O ')+transfer:
      'F '+transfer+(advance?' I':''));
  eq(cpu.mem[addr],store?0x42:0x71);eq(cpu.r[reg],store?0x42:0x71);
  eq(cpu.p,flags);eq(cpu.x,(x+(advance&&!second?1:0))&65535);eq(cpu.y,(y+(advance&&second?1:0))&65535);
  const bus=step.bus.filter(e=>e.phase===transfer);
  eq(bus.length,1);eq(bus[0].address,addr);
}
for(let opcode=0xd0;opcode<0xe0;opcode++){
  const reg=opcode&3, op=(opcode-0xd0)>>2,cpu=setup();
  for(let v=0;v<256;v++)for(let c=0;c<=1;c++){
    cpu.p=0x1e|c;cpu.mem[cpu.pc]=opcode;cpu.r[reg]=v;
    const carry=op%2?(v&1):v>>7;
    const sign=op===3?c:0,low=op===2?c:0;
    const value=op%2?(v>>1)+sign*128:(v*2+low)&255;
    tick(cpu,'F I');eq(cpu.r[reg],value);eq(cpu.p,24|nz(value)|carry);
  }
}
for(let opcode=0xe0;opcode<=0xe8;opcode++){
  for(let p=0;p<32;p++)for(const disp of [0,1,127,128,255]){
    const cpu=setup([opcode,disp],0x80ff);cpu.p=p;
    const flags=[2,2,1,1,4,4,8,8];
    const take=opcode===0xe8||Boolean(p&flags[opcode-0xe0])===!(opcode&1);
    tick(cpu,take?'F O I':'F O');eq(cpu.p,p);eq(cpu.pc,0x8101+(take?s8(disp):0));
  }
}
for(let opcode=0xec;opcode<=0xef;opcode++) {
  const cpu=setup(),reg=opcode&3;
  for(let n=0;n<256;n++){
    cpu.pc=0x400;cpu.mem.set([opcode,0xfe],cpu.pc);cpu.p=31;cpu.r[reg]=n;
    tick(cpu,n===1?'F O I':'F O I I');eq(cpu.r[reg],(n-1)&255);eq(cpu.p,31);eq(cpu.pc,n===1?0x402:0x400);
  }
}
{
 const cpu=setup([0xea,0x00,0x90,0xe9,0x34,0x12]);cpu.mem[0x9000]=0xeb;
 cpu.sp=1;cpu.p=31;
 tick(cpu,'F O O W W I');eq(cpu.pc,0x9000);eq(cpu.sp,0xffff);eq(cpu.mem[0],4);eq(cpu.mem[65535],3);
 tick(cpu,'F R R I');eq(cpu.pc,0x403);eq(cpu.sp,1);
 tick(cpu,'F O O');eq(cpu.pc,0x1234);eq(cpu.p,31);
}
{
 const cpu=setup([0xf0,0,0,0xf1,0xff,0xff,0xf2,0xff,0xf3,1]);
 tick(cpu,'F O O');tick(cpu,'F O O');tick(cpu,'F O I');tick(cpu,'F O I');
 eq(cpu.x,65535);eq(cpu.y,0);
}
function words(cpu){return [(cpu.r[0]<<8)|cpu.r[1],(cpu.r[2]<<8)|cpu.r[3],cpu.x,cpu.y,cpu.sp];}
for(let op=0xf4;op<=0xf7;op++)for(let t=0;t<256;t++){
 const cpu=setup([op,t]);cpu.r.set([0x12,0x34,0xfe,0xdc]);cpu.x=0x123;cpu.y=0x456;cpu.sp=0x9000;cpu.p=0x1e;
 cpu.mem.set([0xdb,0xae],cpu.sp);cpu.mem.set([0x34,0x12],0xfffa);
 const before=words(cpu),r=Array.from(cpu.r);
 const good=op===0xf4?(t>>4)<5 && (t&15)<5:op===0xf7?t<5:t<7;
 if(!good){
  const step=tick(cpu,'F O W W W R R');eq(step.event,'illegal');eq(cpu.pc,0x1234);eq(cpu.sp,0x8ffd);
  eq(Array.from(cpu.mem.slice(cpu.sp,cpu.sp+3)),[0x1e,0,4]);eq(Array.from(cpu.r),r);eq(cpu.x,before[2]);eq(cpu.y,before[3]);continue;
 }
 if(op===0xf4){
  tick(cpu,'F O I I');before[t>>4]=before[t&15];eq(words(cpu),before);eq(cpu.p,0x1e);
 } else if(op===0xf7){
  tick(cpu,'F O I');eq(cpu.pc,before[t]);eq(cpu.p,0x1e);
 } else {
  const word=t===4||t===5;
  const input=word?before[t-2]:(t===6?0x1e:r[t]);
  const push=op===0xf5;
  const phase=push?'W':'R';
  tick(cpu,'F O '+phase+(word?' '+phase:''));
  eq(cpu.sp,0x9000+(push?-1:1)*(word?2:1));
  if(push){
   eq(cpu.mem[cpu.sp],input&255);if(word)eq(cpu.mem[cpu.sp+1],input>>8);
   eq(cpu.p,0x1e);
  }else{
   if(word)eq(words(cpu)[t-2],0xaedb);
   else if(t===6)eq(cpu.p,0xdb&31);
   else eq(cpu.r[t],0xdb);
  }
 }
}
for(let t=0;t<256;t++){
 const cpu=setup([0xfe,t,0xfe]);cpu.p=0x18;cpu.r.set([0x10,0x11,0x12,0x13]);cpu.x=0x0001;cpu.y=0x8000;cpu.sp=0x200;
 const base=(t>>2)&3,reg=t&3;
 if((t&0xe0)||base===3){
   const step=tick(cpu,'F O W W W R R');eq(step.event,'illegal');
   eq(step.bus.filter(e=>e.phase==='O').map(e=>e.address),[0x401]);continue;
 }
 const address=([cpu.x,cpu.y,cpu.sp][base]-2)&65535,store=Boolean(t&16);
 cpu.mem[address]=0xaa;
 tick(cpu,'F O O I '+(store?'W':'R'));eq(cpu.mem[address],store?0x10+reg:0xaa);
 eq(cpu.r[reg],store?0x10+reg:0xaa);eq(cpu.p,0x18);eq(cpu.sp,0x200);eq(cpu.x,1);eq(cpu.y,0x8000);
}
{
 const cpu=setup([0xf8,0xf9,0xfd,0xfc,0xfb,0xff]);
 cpu.mem[0xfffa]=0x20;cpu.mem[0xfffb]=0x80;cpu.mem[0x8020]=0xfa;
 cpu.mem[0xfffe]=0x40;cpu.mem[0xffff]=0x80;cpu.mem[0x8040]=0xfa;
 cpu.irq=true; cpu.p=0x0b; const resetCycles=cpu.cycles;eq(resetCycles,3);
 tick(cpu,'F I');eq(cpu.p,0x1b);
 const irq=tick(cpu,'I W W W R R');eq(irq.opcode,null);eq(irq.event,'IRQ');
 eq(cpu.pc,0x8040);eq(cpu.p,0x0b);eq(Array.from(cpu.mem.slice(0x1fd,0x200)),[0x1b,1,4]);
 tick(cpu,'F R R R I');eq(cpu.pc,0x401);eq(cpu.p,0x1b);
 eq(tick(cpu,'I W W W R R').event,'IRQ');cpu.irq=false;
 tick(cpu,'F R R R I');tick(cpu,'F I');eq(cpu.p,0x0b);
 tick(cpu,'F I');eq(cpu.p,0xb);tick(cpu,'F I');eq(cpu.p,0xa);
 const brk=tick(cpu,'F W W W R R');eq(brk.event,'BRK');eq(cpu.pc,0x8020);
 eq(Array.from(cpu.mem.slice(0x1fd,0x200)),[0xa,5,4]);
 tick(cpu,'F R R R I');eq(cpu.pc,0x405);
 const illegal=tick(cpu,'F W W W R R');eq(illegal.event,'illegal');eq(cpu.pc,0x8020);
 eq(Array.from(cpu.mem.slice(0x1fd,0x200)),[0xa,5,4]);tick(cpu,'F R R R I');eq(cpu.pc,0x405);
 cpu.reset();eq(cpu.pc,0x400);eq(cpu.sp,0x200);eq(cpu.p,0);eq(cpu.cycles,3);eq(cpu.mem[0x8020],0xfa);
}
{
 const cpu=setup();cpu.pc=0xffff;cpu.mem[65535]=0x90;cpu.mem[0]=0xef;tick(cpu,'F O');eq(cpu.r[0],0xef);eq(cpu.pc,1);
 cpu.pc=0xfffe;cpu.mem.set([0xe8,0xfe],65534);tick(cpu,'F O I');eq(cpu.pc,65534);
}
for(let n=0;n<256;n++){
 const cpu=setup([0xf0,0,0x20,0xf1,0,0x30,0x91,n,0xc0,0xcc,0xed,0xfc]);
 for(let i=0;i<256;i++)cpu.mem[0x2000+i]=(5*i+17)&255;
 let count=n||256,steps=0;
 while(cpu.pc!==0x40c&&steps<1000){steps++;cpu.step();}
 eq(steps,3+3*count);eq(cpu.cycles-3,10*count+7);
 eq(cpu.mem.slice(0x2000,0x2000+count),cpu.mem.slice(0x3000,0x3000+count));
}
eq([...examined].sort((a,b)=>a-b),Array.from({length:256},(_,i)=>i));
console.log('S1-R1 test coverage:',examined.size,'opcodes;',checks,'assertions and arithmetic cases');
