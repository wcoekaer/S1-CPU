// Ideal digital package-level test from the KiCad-exported pin connectivity.
// Device pin numbers below come from their functional tables. Edge events
// consume a common snapshot before newly latched outputs propagate.
import fs from 'node:fs';
import assert from 'node:assert/strict';
const file=x=>new URL(x,import.meta.url);
const pins=JSON.parse(fs.readFileSync(file('schematic-pins.json')));
const rom=[1,2,3,4].map(i=>fs.readFileSync(file('../rom/U'+i+'.bin')));
const host=new Uint8Array(65536);host.set(fs.readFileSync(file('../rom/host-bringup.bin')),32768);
const scratch=new Uint8Array(32768);
const names=[...new Set(Object.values(pins).flatMap(Object.values))];
const id=new Map(names.map((s,i)=>[s,i+1]));const v=new Uint8Array(names.length+1);
const net=s=>id.get(s);const U=Array.from({length:27},(_,i)=>Object.fromEntries(Object.entries(pins['U'+i]||{}).map(([p,n])=>[p,net(n)])));
const get=(i,p)=>v[U[i][p]]||0;
let changed=false;
function drive(n,b){if(n&&v[n]!==b){changed=true;v[n]=b;}}
const set=(i,p,b)=>drive(U[i][p],b);
const maddr=[10,9,8,7,6,5,4,3,25,24,21,23,2,26,1],mdata=[11,12,13,15,16,17,18,19];
const ain=[3,4,7,8,13,14,17,18],qout=[2,5,6,9,12,15,16,19],out259=[4,5,6,7,9,10,11,12];
const D=Array.from({length:8},(_,i)=>net('D'+i)),A=Array.from({length:16},(_,i)=>net('A'+i));
const dec=[15,14,13,12,11,10,9,7],mux=[4,3,2,1,15,14,13,12];
const Q=new Uint16Array(27),prev=new Map();
const bit=(n,i)=>(n>>i)&1;
function pack(i,arr){let n=0;for(let j=0;j<arr.length;j++)n|=get(i,arr[j])<<j;return n;}
function bus(arr){let n=0;for(let j=0;j<arr.length;j++)n|=v[arr[j]]<<j;return n;}
const events=[];let clock=0,rd=1,wr=1;
function gates(){
 changed=false;
 for(let i=1;i<=4;i++){
   const n=rom[i-1][pack(i,maddr)];for(let j=0;j<8;j++)set(i,mdata[j],bit(n,j));
 }
 for(const i of [5,6])for(let j=0;j<8;j++)set(i,qout[j],bit(Q[i],j));
 for(const i of [8,9,10])for(let j=0;j<8;j++)set(i,out259[j],bit(Q[i],j));
 for(let j=0;j<8;j++)set(11,19-j,bit(Q[11],j));
 for(const i of [15,16,17,18]){
  set(i,5,bit(Q[i],0));set(i,6,1^bit(Q[i],0));set(i,9,bit(Q[i],1));set(i,8,1^bit(Q[i],1));
 }
 const sel=get(19,1)+2*get(19,2)+4*get(19,3),en=get(19,6)&&!get(19,4)&&!get(19,5);
 for(let j=0;j<8;j++)set(19,dec[j],en&&sel===j?0:1);
 for(const i of [20,21,22,23])for(const [a,b,y] of [[1,2,3],[4,5,6],[9,10,8],[12,13,11]]){
  const x=get(i,a),z=get(i,b);set(i,y,i===20?(x&z):i===21?1^(x&z):x|z);
 }
 for(const [a,y] of [[1,2],[3,4],[5,6],[9,8],[11,10],[13,12]])set(24,y,1^get(24,a));
 const scrEnable=!get(7,20)&&!get(7,22)&&get(7,27),cpuDrive=!get(25,1);
 if(scrEnable&&cpuDrive)throw Error('Scratch bus contention');
 set(7,11,cpuDrive?get(25,2):scrEnable?scratch[pack(7,maddr)]:0);
 set(13,5,get(13,7)?0:get(13,mux[pack(13,[11,10,9])]));
 set(14,7,get(14,1)?0:get(14,[6,5,4,3][pack(14,[14,2])]));
 const read=v[net('RD_n')]===0,dis=!get(12,19)&&get(12,1);
 const data=read?host[bus(A)]:0;
 for(let j=0;j<8;j++)drive(D[j],dis?get(12,2+j):bit(data,j));
}
function edge(key,level){const last=prev.get(key);prev.set(key,level);return last===0&&level===1;}
function settle(initial=false){
 for(let pass=0;pass<24;pass++){
  for(let k=0;k<20;k++){gates();if(!changed)break;if(k===19)throw Error('Unsettled gate chain');}
  const read=v[net('RD_n')],write=v[net('WR_n')];
  if(!initial&& !read&&!get(12,19))throw Error('Host bus contention');
  if(!initial&&rd&&!read)events.push(['R',bus(A),host[bus(A)]]);
  if(!initial&&!wr&&write){assert.ok(bus(A)<32768,'Unexpected ROM write');host[bus(A)]=bus(D);events.push(['W',bus(A),bus(D)]);}
  rd=read;wr=write;
  const next=Q.slice();
  for(const i of [15,16,17,18])for(const [j,clr,d,clk,pre] of [[0,1,2,3,4],[1,13,12,11,10]]){
    const rise=edge(i+'.'+j,get(i,clk));let x=bit(Q[i],j);
    if(!get(i,clr))x=0;else if(!get(i,pre))x=1;else if(rise)x=get(i,d);
    next[i]=(next[i]&~(1<<j))|(x<<j);
  }
  for(const i of [5,6]){
    const rise=edge(i,get(i,11));if(!get(i,1))next[i]=0;else if(rise)next[i]=pack(i,ain);
  }
  if(edge(11,get(11,11)))next[11]=bus(D);
  for(const i of [8,9,10]){
   const sel=pack(i,[1,2,3]);if(!get(i,15))next[i]=0;
   if(!get(i,14))next[i]=(next[i]&~(1<<sel))|(get(i,13)<<sel);
  }
  if(!get(7,20)&&!get(7,27))scratch[pack(7,maddr)]=get(7,11);
  if(next.every((x,i)=>x===Q[i]))return;
  Q.set(next);
 }
 throw Error('Sequential logic did not settle');
}
drive(net('+5V'),1);drive(net('IRQ_n'),1);drive(net('RESET_n'),0);settle(true);
drive(net('RESET_n'),1);settle();
while(clock++<180000&&!host[0x6000]){
 drive(net('MASTER'),1);settle();
 drive(net('MASTER'),0);settle();
}
assert.equal(host[0x6000],0xa5);assert.deepEqual([...host.slice(0x200,0x210)],Array.from({length:16},(_,i)=>i));
assert.deepEqual(events.slice(0,3).map(t=>t.slice(0,2)),[['R',0xfffc],['R',0xfffd],['R',0x8000]]);
console.log('KiCad pin-level bench passed. Reset vectors, boot, all 16 RAM bytes, success signature and bus ownership verified.',clock,'master clocks through signature.');
