import {showSchematic} from './hardware-view.mjs';
import {assemble} from './assembler.mjs';
import {CPU} from './s1-cpu.mjs';
import {forms} from './s1-catalog.mjs';
import {examples} from './examples.mjs';

const $=id=>document.getElementById(id);
const hex=(n,width=2)=>n.toString(16).toUpperCase().padStart(width,'0');
const el=(tag,value,cls)=>{const n=document.createElement(tag);if(value!==undefined)n.textContent=value;if(cls)n.className=cls;return n;};
const cpu=new CPU(), breakpoints=new Set(), rows=new Map();
let image=null,dirty=false,running=false,timer=0,last=null,old={},viewAddress=0x3000,previousPC=null,ignoreBreakpoint=null;
const views=['overview','emulator','instructions','timing','hardware'];
function navigate(){
  const hash=location.hash.slice(1), chosen=views.includes(hash)?hash:'overview';
  for(const id of views) $(id).hidden=id!==chosen;
  for(const a of document.querySelectorAll('nav a')){
    if(a.hash==='#'+chosen)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');
  }
  if(chosen!=='emulator'&&running)stop('Paused.');
  document.title={overview:'S1 Processor Reference',emulator:'CPU emulator · S1',instructions:'Instruction set · S1',timing:'Clock timing · S1',hardware:'Logic board · S1'}[chosen];
  if(chosen==='hardware')showSchematic();
  if(hash!=='main')window.scrollTo(0,0);
}
function status(s,error=false){$('labStatus').textContent=s;$('labStatus').classList.toggle('error',error);}
function controls(){
  $('step').disabled=running||dirty||!image;$('run').disabled=running||dirty||!image;$('pause').disabled=!running;
  $('reset').disabled=dirty||!image;$('assemble').disabled=running;
}
function stop(s){running=false;clearTimeout(timer);controls();if(s)status(s);}
function state(){
  return {A:cpu.r[0],B:cpu.r[1],C:cpu.r[2],D:cpu.r[3],PC:cpu.pc,SP:cpu.sp,X:cpu.x,Y:cpu.y,AB:(cpu.r[0]<<8)|cpu.r[1],CD:(cpu.r[2]<<8)|cpu.r[3],P:cpu.p};
}
function paintState(){
  const now=state();$('registers').replaceChildren();
  for(const group of [['A','B','C','D'],['PC','SP','X','Y'],['AB','CD','P']]){
    const row=el('div',undefined,'regs');
    for(const k of group){
      const n=el('div',undefined,'reg'+(k==='PC'?' pc':'')+(k in old&&old[k]!==now[k]?' changed':''));
      n.append(el('small',k),el('b',hex(now[k],['A','B','C','D','P'].includes(k)?2:4)));row.append(n);
    }$('registers').append(row);
  }
  $('flags').replaceChildren();
  for(const [i,k] of ['CY','Z','N','V','IE'].entries()){
    const bit=(cpu.p>>i)&1,n=el('span',undefined,'flag'+(bit?' on':''));
    n.append(el('small',k),el('b',String(bit)));$('flags').append(n);
  }
  $('clockcount').textContent=String(cpu.cycles-3);$('clocktotal').textContent=String(cpu.cycles);
}
function markCurrent(move){
  if(previousPC!==null)rows.get(previousPC)?.classList.remove('current');
  const r=rows.get(cpu.pc);if(r){r.classList.add('current');if(move){
    const box=r.closest('.listscroll'),t=r.offsetTop-box.querySelector('table').offsetTop;
    if(t<box.scrollTop||t+r.offsetHeight>box.scrollTop+box.clientHeight)box.scrollTop=Math.max(0,t-box.clientHeight/2);
  }}
  previousPC=cpu.pc;
}
function makeListing(){
  rows.clear();$('listing').replaceChildren();
  for(const line of image.listing){
    const tr=el('tr'),cell=el('td'),btn=el('button','$'+hex(line.pc,4),'pcbtn');btn.type='button';
    btn.setAttribute('aria-label','Breakpoint at $'+hex(line.pc,4));btn.setAttribute('aria-pressed',String(breakpoints.has(line.pc)));
    btn.onclick=()=>{if(breakpoints.has(line.pc))breakpoints.delete(line.pc);else breakpoints.add(line.pc);btn.setAttribute('aria-pressed',String(breakpoints.has(line.pc)));};
    cell.append(btn);tr.append(cell,el('td',line.bytes.map(v=>hex(v)).join(' ')),el('td',line.source));$('listing').append(tr);rows.set(line.pc,tr);
  }
}
function paintMemory(){
  $('memory').replaceChildren();const writes=new Set(cpu.lastWrites);
  for(let i=0;i<4;i++){
    const row=el('div',undefined,'memrow'),base=(viewAddress+i*8)&65535;row.append(el('b',hex(base,4)));
    for(let j=0;j<8;j++){
      const a=(base+j)&65535,span=el('span',hex(cpu.mem[a]),'membyte'+(writes.has(a)?' written':''));span.title='$'+hex(a,4);row.append(span);
    }$('memory').append(row);
  }
}
function paintTrace(){
  const bus=last?.bus??[{phase:'I'},{phase:'R',address:0xfffc,value:cpu.mem[0xfffc]},{phase:'R',address:0xfffd,value:cpu.mem[0xfffd]}];
  $('tracepc').textContent=last?(last.event||'FROM')+' $'+hex(last.pc,4):'RESET';$('trace').replaceChildren();
  for(const t of bus){const n=el('span',undefined,'tick');n.append(el('b',t.phase));n.append(el('small',t.address===undefined?'Internal':'$'+hex(t.address,4)),el('small',t.value===undefined?'—':'$'+hex(t.value)));$('trace').append(n);}
}
function paint(move=true){paintState();paintMemory();paintTrace();markCurrent(move);}
function restart(){
  if(!image)return;stop();cpu.mem.set(image.memory);cpu.irq=false;$('irqline').checked=false;cpu.reset();old={};last=null;ignoreBreakpoint=null;
  status('Ready at $'+hex(cpu.pc,4)+'. Reset took 3 clocks.');paint(false);controls();
}
function build(){
  stop();
  try{const result=assemble($('source').value);image=result;dirty=false;breakpoints.clear();makeListing();restart();}
  catch(e){dirty=true;status(e.message,true);controls();}
}
function loadExample(id){
  if(!Object.hasOwn(examples,id))return;
  $('example').value=id;$('source').value=examples[id];setMemory(id==='copy'?0x3000:0x20);build();
}
function setMemory(n){viewAddress=n&65535;$('memaddr').value=hex(viewAddress,4);paintMemory();}
function clockOne(){
  const enabledIRQ=cpu.irq&&Boolean(cpu.p&16);
  if($('stopoutside').checked&&!image.used[cpu.pc]&&!enabledIRQ){stop('Stopped at $'+hex(cpu.pc,4)+' outside assembled memory.');return false;}
  old=state();last=cpu.step();
  if(last.event){stop(last.event+' entry at $'+hex(last.pc,4)+'. Handler PC is $'+hex(cpu.pc,4)+'.');return false;}
  return true;
}
function tick(){
  if(!running)return;
  const speed=$('speed').value, batch=speed==='fast'?200:1;
  for(let i=0;i<batch;i++){
    if(breakpoints.has(cpu.pc)&&ignoreBreakpoint!==cpu.pc){stop('Breakpoint at $'+hex(cpu.pc,4)+'.');break;}
    ignoreBreakpoint=null;if(!clockOne())break;
  }
  paint();if(running)timer=setTimeout(tick,speed==='slow'?250:speed==='normal'?33:8);
}
$('assemble').onclick=build;$('reset').onclick=restart;
$('run').onclick=()=>{if(dirty||!image||running)return;ignoreBreakpoint=cpu.pc;running=true;status('Running.');controls();tick();};
$('pause').onclick=()=>stop('Paused at $'+hex(cpu.pc,4)+'.');
$('step').onclick=()=>{if(dirty||running||!image)return;if(clockOne())status('Stepped from $'+hex(last.pc,4)+' to $'+hex(cpu.pc,4)+' in '+last.cycles+' clocks.');paint();};
$('source').oninput=()=>{dirty=true;stop('Source edited. Assemble to load the changes.');};
$('example').onchange=()=>loadExample($('example').value);
$('openCopy').onclick=()=>loadExample('copy');
$('irqline').onchange=()=>{cpu.irq=$('irqline').checked;};
$('memform').onsubmit=e=>{e.preventDefault();const s=$('memaddr').value.trim().replace(/^(?:0x|\$)/i,'');if(!/^[0-9a-f]{1,4}$/i.test(s)){$('memaddr').setCustomValidity('Enter a hexadecimal address from 0000 to FFFF.');$('memaddr').reportValidity();return;}$('memaddr').setCustomValidity('');setMemory(parseInt(s,16));};
$('memaddr').oninput=()=>$('memaddr').setCustomValidity('');
for(const b of document.querySelectorAll('[data-watch]'))b.onclick=()=>{$('memaddr').setCustomValidity('');setMemory(cpu[b.dataset.watch]);};
function catalog(){
  const q=$('query').value.trim().toLowerCase(), family=$('family').value;
  const match=/^(?:\$|0x)([a-f0-9]{1,2})$/i.exec(q)||/^([a-f0-9]{2})$/i.exec(q);
  const code=match?parseInt(match[1],16):null,items=forms.filter(f=>(family==='All families'||family===f.group)&&(q===''||(code!==null?f.lo<=code&&code<=f.hi:f.syntax.toLowerCase().includes(q))));
  $('matches').textContent=items.length+' matching instruction '+(items.length===1?'form':'forms');$('catalog').replaceChildren();
  for(const f of items){
    const d=el('details',undefined,'refrow'),s=el('summary');
    s.append(el('span',hex(f.lo)+(f.lo!==f.hi?'–'+hex(f.hi):'')),el('strong',f.syntax),el('span',String(f.bytes)),el('span',f.clocks));
    const t=el('div',undefined,'detail');t.append(el('p',f.effect),el('code','Bus '+f.trace+'    ·    Flags written: '+f.flags));
    d.append(s,t);$('catalog').append(d);
  }
}
$('query').oninput=catalog;$('family').onchange=catalog;
function calculate(){
  const n=$('nbytes').valueAsNumber,mhz=$('mhz').valueAsNumber,w=$('waits').valueAsNumber;
  if(!Number.isInteger(n)||n<1||n>256||!Number.isFinite(mhz)||mhz<=0||!Number.isInteger(w)||w<0||w>255){$('calcout').textContent='Enter valid counts and a positive clock frequency.';return;}
  const clocks=10*n+7+(6*n+8)*w;$('calcout').textContent=clocks.toLocaleString()+' clocks  /  '+Number((clocks/mhz).toPrecision(6)).toLocaleString(undefined,{maximumFractionDigits:6})+' µs';
}
for(const id of ['nbytes','mhz','waits'])$(id).oninput=calculate;
window.addEventListener('hashchange',navigate);document.addEventListener('visibilitychange',()=>{if(document.hidden&&running)stop('Paused while this tab is in the background.');});
loadExample('copy');catalog();calculate();navigate();
