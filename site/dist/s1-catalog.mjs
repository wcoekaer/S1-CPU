export const forms = [];

function form(group, lo, hi, syntax, bytes, trace, flags, effect, clocks) {
  forms.push({
    lo, hi, syntax, bytes, clocks: clocks ?? String(trace.split(' ').length),
    flags, effect, trace, group
  });
}

const unchanged = 'None';
const arithmetic = 'N Z CY V';
const logical = 'N Z';

const binary = [
  ['MOV', unchanged, 'Copy s into d. The source and status register retain their values.'],
  ['ADD', arithmetic, 'Store the low byte of d + s in d. CY records unsigned carry and V records signed overflow.'],
  ['ADC', arithmetic, 'Store the low byte of d + s + incoming CY in d. CY records unsigned carry and V records signed overflow.'],
  ['SUB', arithmetic, 'Store the low byte of d − s in d. CY is 1 when the subtraction needs no borrow. V records signed overflow.'],
  ['SBC', arithmetic, 'Store the low byte of d − s − (1 − incoming CY) in d. CY is 1 when the full subtraction needs no borrow. V records signed overflow.'],
  ['AND', logical, 'Replace d with the bitwise AND of d and s. N and Z describe the resulting byte.'],
  ['OR', logical, 'Replace d with the bitwise OR of d and s. N and Z describe the resulting byte.'],
  ['XOR', logical, 'Replace d with the bitwise exclusive OR of d and s. Equal operands clear d.'],
  ['CMP', arithmetic, 'Set flags from d − s and preserve both operands. CY is 1 for unsigned d ≥ s. Z is 1 when the bytes are equal. V records signed overflow.']
];

for (const [i, [mnemonic, flags, effect]] of binary.entries()) {
  form('Register', i * 16, i * 16 + 15, mnemonic + ' d,s', 1, 'F I', flags, effect);
}
form('Register', 0x00, 0x00, 'NOP', 1, 'F I', unchanged,
  'Assembler alias for MOV A,A. Advance to the next instruction with registers and flags unchanged.');

const immediate = [
  ['LD', unchanged, 'Copy the following literal byte into r.'],
  ['ADD', arithmetic, 'Add the literal byte to r and keep the low byte. CY records unsigned carry and V records signed overflow.'],
  ['CMP', arithmetic, 'Set flags from r minus the literal and preserve r. CY is 1 for unsigned r ≥ literal. Z is 1 for equality. V records signed overflow.'],
  ['AND', logical, 'Replace r with its bitwise AND with the literal byte. N and Z describe the result.']
];
for (const [i, [mnemonic, flags, effect]] of immediate.entries()) {
  const lo = 0x90 + 4 * i;
  form('Immediate', lo, lo + 3, mnemonic + ' r,#u8', 2,
    mnemonic === 'LD' ? 'F O' : 'F O I', flags, effect);
}

const memory = [
  [0xa0, 'zp', 2, 'F O', 'in zero page at $0000 + the unsigned address byte', ''],
  [0xa8, 'abs', 3, 'F O O', 'at the 16-bit absolute address encoded low byte first', ''],
  [0xb0, 'X', 1, 'F', 'at the address in X', ''],
  [0xb8, 'Y', 1, 'F', 'at the address in Y', ''],
  [0xc0, 'X+', 1, 'F', 'at the old address in X', ' Then advance X by one modulo 65,536.'],
  [0xc8, 'Y+', 1, 'F', 'at the old address in Y', ' Then advance Y by one modulo 65,536.']
];
for (const [base, mode, bytes, lead, addr, step] of memory) {
  const trail = step ? ' I' : '';
  form('Memory', base, base + 3, 'LD r,[' + mode + ']', bytes, lead + ' R' + trail,
    unchanged, 'Read one byte ' + addr + ' into r.' + step);
  form('Memory', base + 4, base + 7, 'ST [' + mode + '],r', bytes, lead + ' W' + trail,
    unchanged, 'Write r as a single byte ' + addr + '.' + step);
}

const shifts = [
  ['LSL', 'Shift r left one bit. Fill bit 0 with zero and copy old bit 7 to CY.'],
  ['LSR', 'Shift r right one bit. Fill bit 7 with zero and copy old bit 0 to CY.'],
  ['ROL', 'Rotate r left through carry. Fill bit 0 with old CY and copy old bit 7 to CY.'],
  ['ROR', 'Rotate r right through carry. Fill bit 7 with old CY and copy old bit 0 to CY.']
];
for (const [i, [mnemonic, effect]] of shifts.entries()) {
  const lo = 0xd0 + 4 * i;
  form('Shift', lo, lo + 3, mnemonic + ' r', 1, 'F I', 'N Z CY',
    effect + ' N and Z describe the resulting byte.');
}

const tests = [
  ['BEQ','Z = 1'],['BNE','Z = 0'],['BCS','CY = 1'],['BCC','CY = 0'],
  ['BMI','N = 1'],['BPL','N = 0'],['BVS','V = 1'],['BVC','V = 0']
];
for (const [i, [mnemonic, condition]] of tests.entries()) {
  form('Branch', 0xe0 + i, 0xe0 + i, mnemonic + ' rel', 2, 'F O / F O I', unchanged,
    'When ' + condition + ', add the signed displacement to the address of the next instruction. Otherwise fall through. The extra internal clock applies to a taken branch.', '2 / 3');
}
form('Branch', 0xe8, 0xe8, 'BRA rel', 2, 'F O I', unchanged,
  'Always add the signed displacement (−128 to +127) to the address of the next instruction.');
form('Branch', 0xe9, 0xe9, 'JMP abs', 3, 'F O O', unchanged,
  'Load PC with the 16-bit absolute target encoded low byte first.');
form('Branch', 0xea, 0xea, 'CALL abs', 3, 'F O O W W I', unchanged,
  'Push the address of the next instruction, high byte then low, and load PC with the absolute target. SP decreases by two.');
form('Branch', 0xeb, 0xeb, 'RET', 1, 'F R R I', unchanged,
  'Pop PC low then high and resume at the exact saved address. SP increases by two.');
form('Branch', 0xec, 0xef, 'DJNZ r,rel', 2, 'F O I / F O I I', unchanged,
  'Decrement r modulo 256. If the result is nonzero, add the signed displacement to the next PC. The extra internal clock applies to a taken branch.', '3 / 4');

for (const [i, pointer] of ['X','Y'].entries()) {
  form('System', 0xf0 + i, 0xf0 + i, 'LDW ' + pointer + ',#u16', 3, 'F O O', unchanged,
    'Load the following literal word into ' + pointer + '. The first operand byte is low and the second is high.');
  form('System', 0xf2 + i, 0xf2 + i, 'ADDP ' + pointer + ',#s8', 2, 'F O I', unchanged,
    'Add the sign-extended literal (−128 to +127) to ' + pointer + ', wrapping the result to 16 bits.');
}
form('System', 0xf4, 0xf4, 'MOVW wd,ws', 2, 'F O I I', unchanged,
  'Copy the selected source word into the destination. The selector uses destination in bits 7–4 and source in bits 3–0. Codes 0–4 select AB, CD, X, Y and SP.');
form('System', 0xf5, 0xf5, 'PUSH r', 2, 'F O W', unchanged,
  'Select A, B, C or D with operand 0–3. Decrement SP, then write the selected byte at the new SP.');
form('System', 0xf5, 0xf5, 'PUSH X/Y', 2, 'F O W W', unchanged,
  'Select X or Y with operand 4 or 5. Push high then low, decrementing SP before each write.');
form('System', 0xf5, 0xf5, 'PUSH P', 2, 'F O W', unchanged,
  'Use operand 6. Decrement SP and write the packed status byte. Bits 7–5 read as zero.');
form('System', 0xf6, 0xf6, 'POP r', 2, 'F O R', unchanged,
  'Select A, B, C or D with operand 0–3. Read the byte at SP into that register, then increment SP.');
form('System', 0xf6, 0xf6, 'POP X/Y', 2, 'F O R R', unchanged,
  'Select X or Y with operand 4 or 5. Pop low then high, incrementing SP after each read.');
form('System', 0xf6, 0xf6, 'POP P', 2, 'F O R', 'IE V N Z CY',
  'Use operand 6. Restore P from the byte at SP and increment SP. Bits 7–5 ignore writes. The restored IE applies at the next instruction boundary.');
form('Branch', 0xf7, 0xf7, 'JMP w', 2, 'F O I', unchanged,
  'Replace PC with the selected 16-bit register. Operand values 0–4 select AB, CD, X, Y and SP.');
form('System', 0xf8, 0xf8, 'EI', 1, 'F I', 'IE',
  'Set IE to 1. A level-sensitive IRQ can be accepted at the following instruction boundary.');
form('System', 0xf9, 0xf9, 'DI', 1, 'F I', 'IE',
  'Clear IE to 0. Maskable IRQ acceptance is disabled at the following instruction boundary.');
form('System', 0xfa, 0xfa, 'RTI', 1, 'F R R R I', 'IE V N Z CY',
  'Pop P, PC low and PC high, in that order. SP advances three bytes. Resume at the restored address with the restored IE.');
form('System', 0xfb, 0xfb, 'BRK', 1, 'F W W W R R', 'IE',
  'Push the next PC high, PC low and old P. Clear IE and load PC from the little-endian vector at $FFFA. SP decreases by three.');
form('System', 0xfc, 0xfc, 'CLC', 1, 'F I', 'CY', 'Clear carry to 0.');
form('System', 0xfd, 0xfd, 'SEC', 1, 'F I', 'CY', 'Set carry to 1.');
form('Memory', 0xfe, 0xfe, 'LD r,[base+s8]', 3, 'F O O I R', unchanged,
  'With descriptor bit 4 clear, read one byte from base plus signed displacement into r. The base is X, Y or SP and keeps its value. The address wraps to 16 bits.');
form('Memory', 0xfe, 0xfe, 'ST [base+s8],r', 3, 'F O O I W', unchanged,
  'With descriptor bit 4 set, write r to base plus signed displacement. The base is X, Y or SP and keeps its value. The address wraps to 16 bits.');
form('System', 0xff, 0xff, 'Illegal opcode', 1, 'F W W W R R', 'IE',
  'Push the faulting opcode address high, address low and old P. Clear IE and load PC from the vector at $FFFA. SP decreases by three. Returning to the saved PC retries the fault.');

forms.sort((a, b) => a.lo - b.lo || b.hi - a.hi);
