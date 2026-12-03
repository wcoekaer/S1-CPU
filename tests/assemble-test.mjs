import assert from 'node:assert/strict';
import {assemble} from '../site/dist/assembler.mjs';
import {CPU} from '../site/dist/s1-cpu.mjs';
const records=[];
function item(source,encoded) {records.push({source,encoded});}
const r='ABCD', words=['AB','CD','X','Y','SP'], stack=['A','B','C','D','X','Y','P'];
for (const [op,name] of Object.entries(['MOV','ADD','ADC','SUB','SBC','AND','OR','XOR','CMP']))
  for(let d=0;d<4;d++)for(let s=0;s<4;s++)item(name+' '+r[d]+','+r[s],[op*16+4*d+s]);
for(let reg=0;reg<4;reg++){
  const g=r[reg];
  for(const [i,n] of Object.entries(['LD','ADD','CMP','AND']))item(n+' '+g+',#$e7',[0x90+4*i+reg,0xe7]);
  for(const [base,address,extra] of [[0xa0,'$4F',[0x4f]],[0xa8,'$3355',[0x55,0x33]],[0xb0,'X',[]],[0xb8,'Y',[]],[0xc0,'X+',[]],[0xc8,'Y+',[]]]){
    item('LD '+g+',['+address+']',[base+reg,...extra]);
    item('ST ['+address+'],'+g,[base+4+reg,...extra]);
  }
  for(const [i,name] of Object.entries(['LSL','LSR','ROL','ROR']))item(name+' '+g,[0xd0+4*i+reg]);
  item('DJNZ '+g+',next'+g,[0xec+reg,0]);
  for(const [b,p] of Object.entries(['X','Y','SP'])) {
    item('LD '+g+',['+p+'-128]',[0xfe,b*4+reg,0x80]);
    item('ST ['+p+'+127],'+g,[0xfe,16+b*4+reg,0x7f]);
  }
}
for(const [i,n] of Object.entries(['BEQ','BNE','BCS','BCC','BMI','BPL','BVS','BVC','BRA']))
  item(n+' next'+n,[0xe0+Number(i),0]);
item('JMP $a009',[0xe9,9,0xa0]);item('CALL $a009',[0xea,9,0xa0]);item('RET',[0xeb]);
for(const [i,p] of Object.entries(['X','Y'])) {
  item('LDW '+p+',#$db60',[0xf0+Number(i),0x60,0xdb]);
  item('ADDP '+p+',#-127',[0xf2+Number(i),0x81]);
}
for(const [d,a] of Object.entries(words))for(const [s,b] of Object.entries(words))
  item('MOVW '+a+','+b,[0xf4,d*16+Number(s)]);
for(const [s,b] of Object.entries(stack)){
  item('PUSH '+b,[0xf5,Number(s)]);item('POP '+b,[0xf6,Number(s)]);
}
for(const [s,b] of Object.entries(words))item('JMP '+b,[0xf7,Number(s)]);
for(const [name,op] of Object.entries({EI:0xf8,DI:0xf9,RTI:0xfa,BRK:0xfb,CLC:0xfc,SEC:0xfd,NOP:0}))
  item(name,[op]);
const seen = new Set(), source=[];
for(const {source:s} of records) {
 source.push(s);
 const match=/\b(next\w+)/i.exec(s); if(match) source.push(match[1]+':');
}
const all=assemble(source.join('\n'));
assert.equal(all.listing.length,records.length);
for(const [index,rec] of records.entries()){
 const line=all.listing[index];
 assert.deepEqual(line.bytes,rec.encoded,rec.source);
 assert.deepEqual(Array.from(all.memory.slice(line.pc,line.pc+rec.encoded.length)),rec.encoded);
 seen.add(rec.encoded[0]);
}
assert.equal(seen.size,255);assert.ok(!seen.has(255));
function image(s){ const binary=assemble(s),c=new CPU();c.mem.set(binary.memory);c.reset();return {binary,c};}
{
 const {c,binary}=image(`
 .org $4000
 read: LDW X,#input
 LDW Y,#output
 LD B,#16
 copy: LD A,[X+]
 ST [Y+],A
 DJNZ B,copy
 end: BRK
 .org $20f8
 input: .byte 17,19,112,2,6,4,100,0,1,7,0,255,8,15,54,92
 .org $30f8
 output:
 `);
 assert.equal(c.pc,0x4000);
 while(c.pc!==binary.symbols.get('END'))c.step();
 assert.equal(c.cycles-3,167);
 assert.deepEqual(c.mem.slice(0x20f8,0x2108),c.mem.slice(0x30f8,0x3108));
 assert.equal(c.x,0x2108);assert.equal(c.y,0x3108);
}
{
 const {c}=image(`
  LD A,#$12
  LD B,#$ff
  LD C,#0
  LD D,#1
  ADD B,D
  ADC A,C
  MOVW X,AB
  CALL increment
  MOVW CD,X
  BRK
  increment: ADDP X,#1
  RET
 `);
 for(let i=0;i<11;i++)c.step();
 assert.equal(c.x,0x1301);assert.deepEqual(Array.from(c.r),[0x13,0x00,0x13,0x01]);
}
{
 const {c,binary}=image(`
 .org $ffff
 from_here: BRA dest
 .org $ff81
 dest: BRA from_here
 .org $fffc
 .word from_here
 `);
 assert.deepEqual(binary.listing[0].bytes,[0xe8,0x80]);
 assert.deepEqual(binary.listing[1].bytes,[0xe8,0x7c]);
 assert.equal(c.pc,0xffff);c.step();assert.equal(c.pc,0xff81);c.step();assert.equal(c.pc,0xffff);
}
{
 const {binary}=image(`
 .org $10
 below: .byte $33
 .org $8000
 LD A,[zp(below)]
 LD B,[abs($10)]
 LDW X,#later
 LD C,#>later
 LD D,#<later
 ST [X-2],C
 LD C,[SP]
 later: nop
 `);
 const lines=binary.listing;
 assert.deepEqual(lines[0].bytes,[0xa0,0x10]);assert.deepEqual(lines[1].bytes,[0xa9,0x10,0]);
 const target=binary.symbols.get('LATER');
 assert.deepEqual(lines[2].bytes,[0xf0,target&255,target>>8]);
 assert.deepEqual(lines[3].bytes,[0x92,target>>8]);assert.deepEqual(lines[4].bytes,[0x93,target&255]);
 assert.deepEqual(lines[5].bytes,[0xfe,0x12,0xfe]);assert.deepEqual(lines[6].bytes,[0xfe,0x0a,0]);
}
for(const bad of [
 '', 'BAD A', 'LDW X,#65536','LD C,#-129','ADD A,#256','ADDP X,#128','LSL Y','JMP foo','foo: NOP\nfoo: BRK','MOV A,#1','SUB A,#1','LD A,$20','ST [$30],X','BEQ $9000','DJNZ A,$8100','BCS $7f81','LD A,[ZP($100)]','LD A,[SP+128]','ST [X-129],B','MOVW X,P','POP SP','CALL', 'RTI A','.org 8\nNOP\n.org 8\nRET','NOP\n.org $fffd\n.byte 0','P: NOP','.byte #4\nNOP','LD A,[abs($123456)]'
]){
 assert.throws(()=>assemble(bad),undefined,bad);
}
for (const s of ['LD A,#1 2','JMP bad name\nbadname: NOP','LD A,[$0 1]','LD A,[X--1]','LD A,[X+-1]']) {
 try {const {listing}=assemble(s);console.log('Suspicious acceptance:',s,listing[0].bytes);}catch{}
}
console.log(records.length,'valid assembled forms cover',seen.size,'defined primary slots; four integration fixtures and all specified invalid programs passed');
