# S1

S1 is an 8-bit instruction set with four byte registers, 16-bit addresses, and a 64 KiB address space. The JavaScript emulator implements the S1-R1 reference timing. The Rev A breadboard module executes the same instruction set with a slower bit-serial core.

| Directory | Contents |
| --- | --- |
| [site/dist](site/dist/) | Published site, browser assembler and CPU emulator, instruction catalog, examples, board viewer and schematic |
| [docs](docs/) | Original ISA specification, programmer’s manual in PDF and Word, and document generators |
| [fpga/cmod-a7](fpga/cmod-a7/CMOD-A7.txt) | Synthesizable Cmod A7-35T implementation, pinout, Vivado build and RTL verification |
| [hardware](hardware/) | KiCad 9 project, schematic and PCB, hardware guide, BOM, 3D renders, and Gerbers and drills |
| [hardware/rom](hardware/rom/) | Four control EEPROM images, host diagnostic ROM, assembly source, and SHA-256 checksums |
| [hardware/checks](hardware/checks/) | Pin-level simulation, reference vectors, and electrical and layout reports |
| [hardware/routing](hardware/routing/) | Board placement and routing scripts, base board, and final four-layer router input and session |
| [tests](tests/) and [tools](tools/) | Assembler, CPU and ISA checks, and the silicon transistor-count estimate |
| [releases](releases/) | Hardware and fabrication ZIPs and both site deployment archives |
| [archive](archive/) | Earlier routing experiments, document proofs, and development outputs |

## Run the reference site

From the repository root, run the command below and open <http://localhost:8000>. The site uses native JavaScript modules.

```sh
python3 -m http.server --bind 127.0.0.1 --directory site/dist 8000
```

## Run the checks

Run these commands from the repository root with Python 3 and Node.js.

```sh
node tests/assemble-test.mjs
node tests/verify.mjs
python3 tests/isa.py
python3 hardware/design/rom_sim.py
python3 hardware/design/check_vectors.py hardware/checks/reference-vectors.json.gz
node hardware/checks/gate-bench.mjs
```

The [hardware guide](hardware/S1-Hardware-Guide.pdf) covers board power, pin assignments, clock phases, ROM programming and the bring-up diagnostic. Rev A has passed digital simulation and KiCad checks. Physical bring-up remains outstanding.
