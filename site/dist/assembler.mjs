const bytes = ['A','B','C','D'];
const words = ['AB','CD','X','Y','SP'];
const stack = [...bytes,'X','Y','P'];
const rr = ['MOV','ADD','ADC','SUB','SBC','AND','OR','XOR','CMP'];
const branches = ['BEQ','BNE','BCS','BCC','BMI','BPL','BVS','BVC','BRA'];
const fixed = {NOP:0,RET:0xeb,EI:0xf8,DI:0xf9,RTI:0xfa,BRK:0xfb,CLC:0xfc,SEC:0xfd};
const literal = /^-?(?:\d+|\$[0-9a-f]+|0x[0-9a-f]+|%[01]+)$/i;
function fail(message) { throw new Error(message); }
function scalar(value) {
  const neg = value.startsWith('-');
  const u = neg ? value.slice(1) : value;
  const n = u.startsWith('$') ? parseInt(u.slice(1),16) : u.startsWith('%') ? parseInt(u.slice(1),2) : Number(u);
  return neg ? -n : n;
}
function expression(input,symbols,layout) {
  const s=input.trim().replace(/\s*([+-])\s*/g,'$1').replace(/^([<>])\s*/,'$1');
  if(literal.test(s)) return scalar(s);
  const m=/^([<>]?)([a-z_]\w*)([+-](?:\d+|\$[\da-f]+|0x[\da-f]+))?$/i.exec(s);
  if(!m) fail('Invalid number or label "'+input+'".');
  const key=m[2].toUpperCase();
  if(!symbols.has(key)) {
    if(layout) return 0;
    fail('Unknown label "'+m[2]+'".');
  }
  const n=symbols.get(key)+(m[3]? (m[3][0]==='-'?-1:1)*scalar(m[3].slice(1)):0);
  return m[1]==='<' ? n&255 : m[1]==='>' ? (n>>8)&255 : n;
}
function ranged(n,min,max,desc) {
  if(!Number.isSafeInteger(n)||n<min||n>max) fail(desc+' must be in '+min+'…'+max+'.');
  return n;
}
function sel(name,group) {
  const i=group.indexOf(name);
  if(i<0) fail('Expected '+group.join(', ')+' but found "'+name+'".');
  return i;
}
function encode(op,args,pc,symbols,layout) {
  const a=args.map(s=>s.trim().toUpperCase());
  const ev=s=>expression(s,symbols,layout);
  const num=(s,min,max,desc)=>ranged(ev(s),min,max,desc);
  const octet=s=>num(s,-128,255,'Byte value')&255;
  const word=s=>{const v=num(s,0,65535,'Address or word');return [v&255,v>>8];};
  const count=n=>{if(a.length!==n) fail(op+' expects '+n+' operand'+(n===1?'':'s')+'.');};
  const imm=s=>{if(!s?.startsWith('#')) fail('Expected an immediate value beginning with #.');return s.slice(1);};
  function displacement(target,len) {
    const addr=num(target,0,65535,'Branch target');
    if(layout) return 0;
    const raw=(addr-(pc+len))&65535;
    if(raw>127 && raw<0xff80) fail('Branch exceeds its signed 8-bit range.');
    return raw&255;
  }
  if(op==='.BYTE'||op==='.WORD') {
    if(!a.length||a.some(v=>!v)) fail('Missing data value.');
    return op==='.BYTE'?a.map(octet):a.flatMap(word);
  }
  if(Object.hasOwn(fixed,op)) {count(0);return [fixed[op]];}
  if(branches.includes(op)) {count(1);return [0xe0+branches.indexOf(op),displacement(a[0],2)];}
  if(op==='DJNZ') {count(2);return [0xec+sel(a[0],bytes),displacement(a[1],2)];}
  if(op==='JMP'||op==='CALL') {
    count(1);
    if(op==='JMP'&&words.includes(a[0])) return [0xf7,sel(a[0],words)];
    return [op==='JMP'?0xe9:0xea,...word(a[0])];
  }
  if(op==='PUSH'||op==='POP') {count(1);return [op==='PUSH'?0xf5:0xf6,sel(a[0],stack)];}
  if(op==='MOVW') {count(2);return [0xf4,sel(a[0],words)*16+sel(a[1],words)];}
  if(op==='ADDP'||op==='LDW') {
    count(2);const p=sel(a[0],['X','Y']),s=imm(a[1]);
    return op==='ADDP'?[0xf2+p,num(s,-128,127,'Signed displacement')&255]:[0xf0+p,...word(s)];
  }
  const shifts=['LSL','LSR','ROL','ROR'];
  if(shifts.includes(op)) {count(1);return [0xd0+4*shifts.indexOf(op)+sel(a[0],bytes)];}
  if(op==='LD'||op==='ST') {
    count(2);const st=op==='ST', r=sel(a[st?1:0],bytes), mem=a[st?0:1];
    if(!st&&mem.startsWith('#')) return [0x90+r,octet(imm(mem))];
    if(!mem.startsWith('[')||!mem.endsWith(']')) fail('Enclose a memory address in brackets, such as [X+] or [$20].');
    let addr=mem.slice(1,-1).trim().replace(/\s*([+-])\s*/g,'$1');
    let m=/^([XY])(\+?)$/.exec(addr);
    if(m) return [(m[2]?0xc0:0xb0)+(m[1]==='Y'?8:0)+(st?4:0)+r];
    m=/^(X|Y|SP)([+-])(.+)$/.exec(addr);
    if(m||addr==='SP') {
      if(m && /^[+-]/.test(m[3])) fail('Use a single displacement sign.');
      const base=m?m[1]:'SP',d=m?(m[2]==='-'?-1:1)*ev(m[3]):0;
      return [0xfe,(st?16:0)+4*sel(base,['X','Y','SP'])+r,ranged(d,-128,127,'Indexed displacement')&255];
    }
    const forced=/^(ZP|ABS)\((.+)\)$/.exec(addr);
    if(forced) addr=forced[2];
    const zp=forced?forced[1]==='ZP':literal.test(addr)&&ev(addr)>=0&&ev(addr)<=255;
    return zp?[0xa0+(st?4:0)+r,num(addr,0,255,'Zero-page address')]:[0xa8+(st?4:0)+r,...word(addr)];
  }
  if(rr.includes(op)) {
    count(2);const d=sel(a[0],bytes);
    if(a[1].startsWith('#')) {
      const b={ADD:0x94,CMP:0x98,AND:0x9c}[op];
      if(b===undefined) fail(op+' has no immediate form.');
      return [b+d,octet(imm(a[1]))];
    }
    return [rr.indexOf(op)*16+d*4+sel(a[1],bytes)];
  }
  fail('Unknown instruction "'+op+'".');
}
export function assemble(source) {
  if(source.length>262144) fail('Source exceeds 256 KiB.');
  const symbols=new Map(), listing=[], memory=new Uint8Array(65536), used=new Uint8Array(65536);
  const lines=source.split(/\r?\n/);
  let entry=null;
  for(const layout of [true,false]) {
    let pc=0x8000;
    lines.forEach((raw,i)=>{
      try {
        let s=raw.split(';')[0].trim();
        const lab=/^([a-z_]\w*)\s*:/i.exec(s);
        if(lab) {
          const key=lab[1].toUpperCase();
          if(layout) {
            if(symbols.has(key)||[...words,...stack].includes(key)) fail('Duplicate or reserved label "'+lab[1]+'".');
            symbols.set(key,pc);
          }
          s=s.slice(lab[0].length).trim();
        }
        if(!s) return;
        const token=/^(\S+)(?:\s+(.*))?$/.exec(s);
        const op=token[1].toUpperCase(), operands=token[2]?.split(',').map(v=>v.trim())??[];
        if(op==='.ORG') {
          if(operands.length!==1||!literal.test(operands[0])) fail('.org requires a numeric address.');
          pc=ranged(scalar(operands[0]),0,65535,'Origin');return;
        }
        const data=encode(op,operands,pc,symbols,layout);
        if(!layout) {
          if(!op.startsWith('.')) { listing.push({pc,line:i+1,source:s,bytes:data});entry??=pc; }
          data.forEach((value,k)=>{
            const addr=(pc+k)&65535;
            if(used[addr]) fail('Output overlaps address $'+addr.toString(16).toUpperCase()+'.');
            used[addr]=1;memory[addr]=value;
          });
        }
        pc=(pc+data.length)&65535;
      } catch(e) { fail('Line '+(i+1)+': '+e.message); }
    });
  }
  if(entry===null) fail('Add at least one instruction.');
  if(used[0xfffc]!==used[0xfffd]) fail('Supply both bytes of the reset vector, or leave both unspecified.');
  if(!used[0xfffc]) {memory[0xfffc]=entry&255;memory[0xfffd]=entry>>8;}
  return {memory,used,listing,symbols};
}
