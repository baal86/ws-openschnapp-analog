#!/usr/bin/env python3
"""Generate the detector views from the staged configuration."""
from pathlib import Path

from generator.config import load_config
from generator.topologies import TOPOLOGIES

from generator.magic import magic
from generator.verilog import blackbox, netlist
from generator.liberty import liberty
from generator.rnm import render_rnm

def write_if_changed(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = content.encode() if isinstance(content, str) else content
    if not path.exists() or path.read_bytes() != data:
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_bytes(data)
        tmp.replace(path)


def generate(output):
    c = load_config(output / "config.yaml", "technologies")
    if c.topology not in TOPOLOGIES:
        raise ValueError(f"Unknown topology: {c.topology}")

    topology = TOPOLOGIES[c.topology]
    macro = topology.compile_sensor(c)
    write_if_changed(output / f"mag/{c.name}.mag", magic(macro))
    write_if_changed(output / f"src/{c.name}.v", blackbox(macro))
    write_if_changed(output / f"src/{c.name}.nl.v", netlist(macro, topology))
    write_if_changed(output / f"lib/{c.name}.lib", liberty(macro))
    rnm = render_rnm(macro)
    if rnm is not None:
        model, testbench = rnm
        write_if_changed(output / f"rnm/{c.name}.rnm.sv", model)
        write_if_changed(output / f"rnm/{c.name}.rnm_tb.sv", testbench)


if __name__ == "__main__":
    generate(Path("build"))
