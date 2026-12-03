// S1 ISA v0.1, S1-R1 zero-wait-state reference implementation.
const CY = 1, Z = 2, N = 4, V = 8, IE = 16;
const FLAG_MASK = CY | Z | N | V | IE;
const CONDITION_FLAGS = [Z, CY, N, V];

function signedByte(value) {
  return (value & 0x80) ? value - 0x100 : value;
}

function nz(value) {
  return ((value & 0xff) === 0 ? Z : 0) | (value & 0x80 ? N : 0);
}

export class CPU {
  #bus = [];

  constructor() {
    this.mem = new Uint8Array(0x10000);
    this.r = new Uint8Array(4);
    this.irq = false;
    this.reset();
  }

  reset() {
    this.r.fill(0);
    this.x = 0;
    this.y = 0;
    this.sp = 0x0200;
    this.p = 0;
    this.cycles = 0;
    this.lastWrites = [];
    this.#bus = [];
    this.#internal();
    this.pc = this.#vector(0xfffc);
    this.cycles = this.#bus.length;
  }

  step() {
    const pc = this.pc;
    this.#bus = [];
    this.lastWrites = [];
    let opcode = null;
    let event = '';
    if (this.irq && (this.p & IE)) {
      this.#internal();
      this.#enter(pc, 0xfffe);
      event = 'IRQ';
    } else {
      opcode = this.#fetch('F');
      event = this.#execute(opcode, pc) || '';
    }
    const bus = this.#bus;
    const cycles = bus.length;
    this.cycles += cycles;
    return { pc, opcode, cycles, trace: bus.map(tick => tick.phase).join(' '), event, bus };
  }

  #read(address, phase = 'R') {
    const value = this.mem[address];
    this.#bus.push({phase, address, value});
    return value;
  }

  #write(address, value) {
    this.mem[address] = value;
    this.lastWrites.push(address);
    this.#bus.push({phase: 'W', address, value: value & 0xff});
  }

  #internal() {
    this.#bus.push({phase: 'I'});
  }

  #fetch(phase = 'O') {
    const value = this.#read(this.pc, phase);
    this.pc = (this.pc + 1) & 0xffff;
    return value;
  }

  #fetchWord() {
    const low = this.#fetch();
    return low | (this.#fetch() << 8);
  }

  #vector(address) {
    const low = this.#read(address);
    return low | (this.#read(address + 1) << 8);
  }

  #push(byte) {
    this.sp = (this.sp - 1) & 0xffff;
    this.#write(this.sp, byte & 0xff);
  }

  #pop() {
    const byte = this.#read(this.sp);
    this.sp = (this.sp + 1) & 0xffff;
    return byte;
  }

  #pushWord(word) {
    this.#push(word >> 8);
    this.#push(word);
  }

  #popWord() {
    const low = this.#pop();
    return low | (this.#pop() << 8);
  }

  #enter(savedPC, vector) {
    this.#pushWord(savedPC);
    this.#push(this.p);
    this.p &= ~IE;
    this.pc = this.#vector(vector);
  }

  #word(selector) {
    if (selector < 2) {
      const high = selector * 2;
      return (this.r[high] << 8) | this.r[high + 1];
    }
    return selector === 2 ? this.x : selector === 3 ? this.y : this.sp;
  }

  #setWord(selector, value) {
    if (selector < 2) {
      const high = selector * 2;
      this.r[high] = value >> 8;
      this.r[high + 1] = value;
    } else if (selector === 2) {
      this.x = value;
    } else if (selector === 3) {
      this.y = value;
    } else {
      this.sp = value;
    }
  }

  #alu(operation, dest, source) {
    const left = this.r[dest];
    this.#internal();
    if (operation === 0) {
      this.r[dest] = source;
      return;
    }
    if (operation >= 5 && operation <= 7) {
      const value = operation === 5 ? left & source
                  : operation === 6 ? left | source : left ^ source;
      this.r[dest] = value;
      this.p = (this.p & ~(N | Z)) | nz(value);
      return;
    }
    const subtract = operation === 3 || operation === 4 || operation === 8;
    const addCarry = operation === 2 && (this.p & CY) ? 1 : 0;
    const borrow = operation === 4 && !(this.p & CY) ? 1 : 0;
    const value = subtract ? left - source - borrow : left + source + addCarry;
    const signed = subtract ? signedByte(left) - signedByte(source) - borrow
                            : signedByte(left) + signedByte(source) + addCarry;
    const carry = subtract ? value >= 0 : value > 255;
    this.p = (this.p & IE) | nz(value) | (carry ? CY : 0)
           | (signed < -128 || signed > 127 ? V : 0);
    if (operation !== 8) this.r[dest] = value;
  }

  #shift(opcode) {
    const dest = opcode & 3;
    const value = this.r[dest];
    const right = Boolean(opcode & 4);
    const input = (opcode & 8) && (this.p & CY) ? 1 : 0;
    const carry = right ? value & 1 : value >> 7;
    const result = right ? (value >> 1) | (input << 7) : (value << 1) | input;
    this.#internal();
    this.r[dest] = result;
    this.p = (this.p & ~(Z | N | CY)) | nz(result) | carry;
  }

  #transfer(store, reg, address) {
    if (store) this.#write(address, this.r[reg]);
    else this.r[reg] = this.#read(address);
  }

  #branch(displacement, taken) {
    if (taken) {
      this.#internal();
      this.pc = (this.pc + signedByte(displacement)) & 0xffff;
    }
  }

  #illegal(pc) {
    this.#enter(pc, 0xfffa);
    return 'illegal';
  }

  #execute(opcode, pc) {
    const reg = opcode & 3;
    if (opcode < 0x90) {
      const dest = (opcode >> 2) & 3;
      this.#alu(opcode >> 4, dest, this.r[reg]);
      return;
    }
    if (opcode < 0xa0) {
      const value = this.#fetch();
      const form = (opcode >> 2) & 3;
      if (form === 0) this.r[reg] = value;
      else this.#alu([0, 1, 8, 5][form], reg, value);
      return;
    }
    if (opcode < 0xb0) {
      const address = opcode & 8 ? this.#fetchWord() : this.#fetch();
      this.#transfer(opcode & 4, reg, address);
      return;
    }
    if (opcode < 0xd0) {
      const pointer = opcode & 8 ? 'y' : 'x';
      this.#transfer(opcode & 4, reg, this[pointer]);
      if (opcode >= 0xc0) {
        this.#internal();
        this[pointer] = (this[pointer] + 1) & 0xffff;
      }
      return;
    }
    if (opcode < 0xe0) {
      this.#shift(opcode);
      return;
    }
    if (opcode <= 0xe8) {
      const displacement = this.#fetch();
      const flag = CONDITION_FLAGS[(opcode & 7) >> 1];
      const set = Boolean(this.p & flag);
      const taken = opcode === 0xe8 || set !== Boolean(opcode & 1);
      this.#branch(displacement, taken);
      return;
    }
    if (opcode >= 0xec && opcode <= 0xef) {
      const displacement = this.#fetch();
      this.#internal();
      this.r[reg]--;
      this.#branch(displacement, this.r[reg] !== 0);
      return;
    }
    switch (opcode) {
      case 0xe9:
        this.pc = this.#fetchWord();
        return;
      case 0xea: {
        const target = this.#fetchWord();
        this.#pushWord(this.pc);
        this.#internal();
        this.pc = target;
        return;
      }
      case 0xeb:
        this.pc = this.#popWord();
        this.#internal();
        return;
      case 0xf0:
      case 0xf1:
        this[opcode === 0xf0 ? 'x' : 'y'] = this.#fetchWord();
        return;
      case 0xf2:
      case 0xf3: {
        const pointer = opcode === 0xf2 ? 'x' : 'y';
        const displacement = signedByte(this.#fetch());
        this.#internal();
        this[pointer] = (this[pointer] + displacement) & 0xffff;
        return;
      }
      case 0xf4: {
        const selector = this.#fetch();
        const dest = selector >> 4;
        const source = selector & 15;
        if (dest > 4 || source > 4) return this.#illegal(pc);
        const word = this.#word(source);
        this.#internal();
        this.#internal();
        this.#setWord(dest, word);
        return;
      }
      case 0xf5:
      case 0xf6: {
        const selector = this.#fetch();
        if (selector > 6) return this.#illegal(pc);
        if (selector === 4 || selector === 5) {
          const pointer = selector === 4 ? 'x' : 'y';
          if (opcode === 0xf5) this.#pushWord(this[pointer]);
          else this[pointer] = this.#popWord();
        } else if (opcode === 0xf5) {
          this.#push(selector === 6 ? this.p : this.r[selector]);
        } else if (selector === 6) {
          this.p = this.#pop() & FLAG_MASK;
        } else {
          this.r[selector] = this.#pop();
        }
        return;
      }
      case 0xf7: {
        const selector = this.#fetch();
        if (selector > 4) return this.#illegal(pc);
        this.#internal();
        this.pc = this.#word(selector);
        return;
      }
      case 0xf8:
        this.#internal();
        this.p |= IE;
        return;
      case 0xf9:
        this.#internal();
        this.p &= ~IE;
        return;
      case 0xfa:
        this.p = this.#pop() & FLAG_MASK;
        this.pc = this.#popWord();
        this.#internal();
        return;
      case 0xfb:
        this.#enter(this.pc, 0xfffa);
        return 'BRK';
      case 0xfc:
        this.#internal();
        this.p &= ~CY;
        return;
      case 0xfd:
        this.#internal();
        this.p |= CY;
        return;
      case 0xfe: {
        const descriptor = this.#fetch();
        const base = (descriptor >> 2) & 3;
        if ((descriptor & 0xe0) || base === 3) return this.#illegal(pc);
        const pointer = base === 0 ? this.x : base === 1 ? this.y : this.sp;
        const displacement = signedByte(this.#fetch());
        this.#internal();
        this.#transfer(descriptor & 0x10, descriptor & 3, (pointer + displacement) & 0xffff);
        return;
      }
      case 0xff:
        return this.#illegal(pc);
    }
  }
}
