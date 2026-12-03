"""Pack the Rev A programmer images for Verilog and Vivado $readmemh."""
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parent
ROM = HERE.parents[1] / "hardware" / "rom"


def image(name):
    data = (ROM / name).read_bytes()
    if len(data) != 32768:
        raise ValueError(f"{name} must be 32 KiB")
    return data


def prepare(output):
    chips = [image(f"U{i}.bin") for i in range(1, 5)]
    output.mkdir(parents=True, exist_ok=True)
    with (output / "s1-control.mem").open("w", encoding="ascii") as dest:
        for lo, hi, bit_address, command in zip(*chips):
            if command & 0xf0:
                raise ValueError("U4 has nonzero bits on unconnected outputs")
            dest.write(f"{command:x}{bit_address:02x}{hi:02x}{lo:02x}\n")
    memory = bytes(32768) + image("host-bringup.bin")
    (output / "s1-demo.mem").write_text("".join(f"{b:02x}\n" for b in memory), encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=HERE / "build")
    prepare(parser.parse_args().output)
