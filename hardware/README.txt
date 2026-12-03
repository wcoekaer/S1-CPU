S1 bit-serial logic CPU | Prototype revision A

Open S1-Serial-A.kicad_pro in KiCad 9. The schematic uses the project-local S1.kicad_sym library, with ICs shown as numbered package blocks. Signal labels are global. S1-Hardware-Guide.pdf contains the breadboard pinout and the RAM/ROM hookup. BOM.txt lists fitted parts and mechanical hardware.

Four 32 KiB control EEPROMs plug into the processor module. Program U1 through U4 with their correspondingly named files in rom. The separate file host-bringup.bin goes in the host ROM at $8000. Its source is bringup.s. rom/SHA256SUMS lists the programmer images in that directory.

To rebuild the control EEPROMs with Python 3:
  python3 design/microcode.py

To reproduce functional verification:
  python3 design/rom_sim.py
  python3 design/check_vectors.py checks/reference-vectors.json.gz
  node checks/gate-bench.mjs

The first test boots and runs a complete 16-byte copy. The second compares 2,817 test cases to the S1 ISA emulator. The third uses pin connectivity exported from the actual KiCad schematic and independent functional models for the IC packages. It exercises the reset and clock divider, both external buses, the boot-ROM check and the RAM signature. It models ideal digital edges and stable propagation, with no analog timing or signal-integrity model.

The external data bus and software remain 8 bits wide. One full internal microstep uses four master clocks. The timing table for the parallel S1-R1 model on the website is a different implementation. The silicon, supply, breadboard loads, pulse timing and mechanical fit need verification on the first article.
