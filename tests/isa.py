from itertools import product

regs = "ABCD"
rr = ["MOV", "ADD", "ADC", "SUB", "SBC", "AND", "OR", "XOR", "CMP"]
op = {}
def add(b, name, size):
    assert 0 <= b <= 255 and b not in op
    op[b] = (name, size)

for family, name in enumerate(rr):
    for d, s in product(range(4), repeat=2):
        add(16 * family + 4 * d + s, f"{name} {regs[d]},{regs[s]}", 1)

groups = [
    ("LD R,#u8", 2), ("ADD R,#u8", 2), ("CMP R,#u8", 2), ("AND R,#u8", 2),
    ("LD R,[zp]", 2), ("ST [zp],R", 2), ("LD R,[abs]", 3), ("ST [abs],R", 3),
    ("LD R,[X]", 1), ("ST [X],R", 1), ("LD R,[Y]", 1), ("ST [Y],R", 1),
    ("LD R,[X+]", 1), ("ST [X+],R", 1), ("LD R,[Y+]", 1), ("ST [Y+],R", 1),
    ("LSL R", 1), ("LSR R", 1), ("ROL R", 1), ("ROR R", 1),
]
import re
for i, (template, size) in enumerate(groups):
    for r in range(4):
        add(0x90 + i*4 + r, re.sub(r"\bR\b", regs[r], template), size)
for i, name in enumerate("BEQ BNE BCS BCC BMI BPL BVS BVC BRA".split()):
    add(0xe0+i, name+" rel", 2)
for i, (name, size) in enumerate([("JMP abs",3),("CALL abs",3),("RET",1)]):
    add(0xe9+i, name, size)
for i, name in enumerate(regs):
    add(0xec+i, f"DJNZ {name},rel", 2)
frow = [
    ("LDW X,#u16",3),("LDW Y,#u16",3),("ADDP X,#s8",2),("ADDP Y,#s8",2),
    ("MOVW w,w",2),("PUSH t",2),("POP t",2),("JMP w",2),
    ("EI",1),("DI",1),("RTI",1),("BRK",1),("CLC",1),("SEC",1),
    ("indexed",3),("illegal",1),
]
for i, (name, size) in enumerate(frow):
    add(0xf0+i,name,size)
assert set(op) == set(range(256))
assert len(set(name for name,size in op.values())) == 256

def sign8(n):
    return n-256 if n >= 128 else n

def run_copy(n, x, y):
    code = bytes([0xf0, x & 255, x >> 8, 0xf1, y & 255, y >> 8, 0x91, n, 0xc0, 0xcc, 0xed, 0xfc])
    mem = bytearray((j*29+7) & 255 for j in range(65536))
    mem[0x8000:0x800c] = code
    count = n or 256
    expected = bytes(mem[(x+i)&65535] for i in range(count))
    pc = 0x8000
    data = [0]*4
    pointers = [0,0]
    fetches = reads = writes = 0
    while pc != 0x800c:
        inst = mem[pc]
        name, size = op[inst]
        operands = mem[pc+1:pc+size]
        pc += size
        fetches += size
        if name.startswith("LDW "):
            pointers[inst-0xf0] = int.from_bytes(operands, "little")
        elif name == "LD B,#u8":
            data[1] = operands[0]
        elif name == "LD A,[X+]":
            data[0] = mem[pointers[0]]
            pointers[0] = (pointers[0]+1)&65535
            reads += 1
        elif name == "ST [Y+],A":
            mem[pointers[1]] = data[0]
            pointers[1] = (pointers[1]+1)&65535
            writes += 1
        elif name == "DJNZ B,rel":
            data[1] = (data[1]-1)&255
            if data[1]:
                pc += sign8(operands[0])
        else:
            raise AssertionError(name)
        assert fetches <= 8+4*count
    assert bytes(mem[(y+i)&65535] for i in range(count)) == expected
    assert pointers == [(x+count)&65535, (y+count)&65535] and data[1] == 0
    assert (fetches, reads, writes) == (8+4*count, count, count)
for n in range(256):
    run_copy(n,0xfff8,0x30f8)
run_copy(16,0x2000,0x3000)
run_copy(16,0x2000,0xfff8)
def word_math(a,b,sub):
    r=[a>>8,a&255,b>>8,b&255]
    cy=0
    for opcode in bytes.fromhex("37 42" if sub else "17 22"):
        mnemonic=op[opcode][0].split()[0]
        d,s=(opcode>>2)&3,opcode&3
        if mnemonic in ("SUB","SBC"):
            v=r[d]-r[s]-(int(not cy) if mnemonic=="SBC" else 0)
            cy=int(v>=0)
        else:
            assert mnemonic in ("ADD","ADC")
            v=r[d]+r[s]+(cy if mnemonic=="ADC" else 0)
            cy=int(v>255)
        r[d]=v&255
    result=a-b if sub else a+b
    assert r[0]*256+r[1]==result&65535
    assert cy==int(result>=0 if sub else result>65535)
for a,b in product([0,1,127,128,255,256,0x12ff,0x7fff,0x8000,0xffff], repeat=2):
    for sub in (False,True): word_math(a,b,sub)
print("All 256 primary entries unique. Copy checked for every byte count, page and address wrap; two-byte addition and subtraction checked.")
