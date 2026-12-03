# S1 CPU

S1 is an 8-bit processor with four byte registers, 16-bit addresses, and 64 KiB of address space. You can step through S1 assembly in a browser, follow the signals on the Rev A breadboard module’s schematic, or run the same instruction set on a Digilent Cmod A7-35T FPGA.

<p align="center">
  <a href="hardware/S1-Module.png"><img src="hardware/S1-Module.png" width="540" alt="KiCad render of the S1 Rev A CPU module showing its four control EEPROMs and breadboard connector"></a>
  <br>
  <em>S1 Rev A · Component-side render of the bit-serial CPU module</em>
</p>

[Programmer’s manual (PDF)](docs/s1-programmers-manual.pdf) · [ISA specification (PDF)](docs/s1-isa-v0.1.pdf) · [Hardware guide (PDF)](hardware/S1-Hardware-Guide.pdf) · [FPGA build guide](fpga/cmod-a7/CMOD-A7.txt)

## Try the CPU in your browser

From the repository root, start the reference site with Python 3.

```sh
python3 -m http.server --bind 127.0.0.1 --directory site/dist 8000
```

Open the [local emulator](http://127.0.0.1:8000/#emulator), select **Buffer copy**, and click **Assemble**. Click **Step** to watch X and Y advance, or **Run** to copy all 16 bytes from `$2000` to `$3000`. The copy loop fits in four bytes of machine code.

```asm
copy:   LD   A,[X+]     ; Read one byte and advance the source pointer
        ST   [Y+],A     ; Write it and advance the destination pointer
        DJNZ B,copy     ; Count down and repeat while B is nonzero
```

## Explore the implementations

| Implementation | What to explore |
| --- | --- |
| [S1-R1 reference emulator](site/dist/) | The browser assembler, instruction catalog, and bus trace show how each instruction executes under S1-R1 timing. |
| [Rev A breadboard module](hardware/) | The KiCad schematic and four-layer PCB implement the CPU with a slower bit-serial core. Four socketed EEPROMs hold the microcode. Digital simulation and KiCad checks have passed. Physical bring-up is pending. |
| [Cmod A7-35T FPGA](fpga/cmod-a7/) | The Verilog core uses the Rev A microcode. The build guide covers Vivado, the pinout, and a USB-powered memory diagnostic that reports its result on the board LEDs. |

## Run the checks

From the repository root, check the assembler, emulator, and instruction set with Node.js and Python 3.

```sh
node tests/assemble-test.mjs
node tests/verify.mjs
python3 tests/isa.py
```

To check the Rev A hardware model, run the microcode simulation, compare it against the reference vectors, and exercise the exported schematic at pin level.

```sh
python3 hardware/design/rom_sim.py
python3 hardware/design/check_vectors.py hardware/checks/reference-vectors.json.gz
node hardware/checks/gate-bench.mjs
```

## Design files and releases

| Files | Contents |
| --- | --- |
| [Documentation](docs/) | ISA specification, programmer’s manual in PDF and Word, and their source generators |
| [Control and diagnostic ROMs](hardware/rom/) | Four EEPROM images, host diagnostic ROM, assembly source, and SHA-256 checksums |
| [Hardware checks](hardware/checks/) | Reference vectors, pin-level simulation, and electrical and layout reports |
| [Fabrication files](hardware/fabrication/) and [routing](hardware/routing/) | Gerbers, drills, board placement scripts, and router inputs and outputs |
| [Tests](tests/) and [tools](tools/) | Assembler and CPU checks, plus the silicon transistor-count estimate |
| [Releases](releases/) and [development archive](archive/) | Hardware and fabrication ZIPs, site snapshots, and earlier design work |
