"""Generate one schematic DUT and resolve its technology's model library."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def generate(cell, source, template, output):
    # Use the same startup script and model directory as interactive Xschem.
    source = source.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.resolve()) as tmp:
        work = Path(tmp)
        command = """
            set lvs_netlist 0
            set top_is_subckt 1
            set local_netlist_dir 0
            set netlist_dir $::env(AVERIF_OUT)
            xschem netlist -file dut.spice
            set fd [open [file join $netlist_dir model.path] w]
            puts $fd [file normalize [file join [set 180MCU_MODELS] sm141064.ngspice]]
            close $fd
        """
        subprocess.run(
            ["xschem", "-x", "-q", cell + ".sch", "--command", command],
            cwd=source, check=True, env={**os.environ, "AVERIF_OUT": tmp},
        )
        model = Path((work / "model.path").read_text().strip())
        if not model.is_file():
            raise SystemExit(f"Missing GF180 model library: {model}")
        lines = (work / "dut.spice").read_text().splitlines()
        # The symbol's ordered ports are the interface used by the fixtures.
        expected = (output.parent / "ports.txt").read_text().lower().split()
        headers = [s.lower().split() for s in lines
                   if s.lower().split()[:2] == [".subckt", cell.lower()]]
        if headers != [[".subckt", cell.lower(), *expected]]:
            raise SystemExit(f"{cell}: expected ports {expected}, found {headers}")
        # averif supplies the outer deck terminator.
        deck = [s for s in lines if s.strip().lower() != ".end"]
        (output / (cell + ".spice")).write_text("\n".join(deck) + "\n")
        (output / "nom.cir").write_text(template.read_text().replace("@MODEL@", str(model)))


if __name__ == "__main__":
    generate(sys.argv[1], *(Path(arg) for arg in sys.argv[2:]))
