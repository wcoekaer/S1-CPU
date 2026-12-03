import {CPU} from '../../site/dist/s1-cpu.mjs';
const cases=[];let seed=7;
const rand=()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed>>>24;};
function snap(c){return [...c.r,c.x&255,c.x>>>8,c.y&255,c.y>>>8,c.sp&255,c.sp>>>8,c.pc&255,c.pc>>>8,c.p];}
function test(op,d1,d2,mode=0,irq=false){
const c=new CPU();c.r.set([rand(),rand(),rand(),rand()]);if(mode%3===0)c.r[op&3]=1;
c.x=mode%2?0xffff:0x21ff;c.y=mode%2?0:0x3001;c.sp=mode%3?0x100:0x20;c.pc=mode%4?0x8000:0xffff;c.p=mode%2?31:0;c.irq=irq;
const pc=c.pc;const setup=[[0xfffa,0x20],[0xfffb,0x93],[0xfffe,0x20],[0xffff,0x82],[0,rand()],[0x21ff,rand()],[0x3001,rand()],[0x100,rand()],[0x101,rand()],[0x102,rand()],[pc,op],[(pc+1)&65535,d1],[(pc+2)&65535,d2]];
for(const [addr,v] of setup)c.mem[addr]=v;
const before=snap(c);const result=c.step();
cases.push({setup,before,after:snap(c),irq, bus:result.bus.filter(t=>t.phase!=='I').map(t=>[t.phase==='O'?'R':t.phase,t.address,t.value])});
}
for(let i=0;i<256;i++)for(let v=0;v<6;v++)test(i,rand(),rand(),v);
for(const op of [0xf4,0xf5,0xf6,0xf7,0xfe])for(let i=0;i<256;i++)test(op,i,rand(),i);
test(0,0,0,1,true);
process.stdout.write(JSON.stringify(cases));
