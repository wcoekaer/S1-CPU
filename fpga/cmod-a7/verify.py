"""Run the board and full instruction RTL regressions with Icarus Verilog."""
import gzip
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from prepare_roms import HERE, ROM, prepare

sys.path.insert(0, str(ROM.parent / "design"))
from microcode import boundary, resolve


def write_vectors(path):
    with gzip.open(ROM.parent / "checks/reference-vectors.json.gz", "rt") as source:
        cases = json.load(source)
    with path.open("w", encoding="ascii") as output:
        print(resolve(boundary), len(cases), file=output)
        kinds = {"R": 0, "F": 1, "W": 2}
        for case in cases:
            before = bytes(reversed(case["before"])).hex()
            after = bytes(reversed(case["after"])).hex()
            print(before, after, int(case["irq"]), len(case["bus"]), file=output)
            for kind, address, data in case["bus"]:
                print(f"{kinds[kind]:x}{address:04x}{data:02x}", file=output)


def main():
    with TemporaryDirectory(prefix="s1-cmod-") as folder:
        work = Path(folder)
        prepare(work)
        write_vectors(work / "vectors.txt")
        for bench in ("vectors_tb", "board_tb"):
            subprocess.run(["iverilog", "-g2012", "-Wall", "-s", bench, "-o", bench,
                            HERE / "rtl/s1_serial.v", HERE / "rtl/s1_cmod_a7.v",
                            HERE / "sim" / (bench + ".sv")], cwd=work, check=True)
            subprocess.run(["vvp", bench], cwd=work, check=True)


if __name__ == "__main__":
    main()
