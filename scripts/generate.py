#!/usr/bin/env python3
"""Resolve a family or array and emit views or settings for Make."""
from pathlib import Path

from generator.config import load_config
from generator.topologies import TOPOLOGIES

from generator.renderers import magic, verilog, liberty

def write_if_changed(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = content.encode() if isinstance(content, str) else content
    if not path.exists() or path.read_bytes() != data:
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_bytes(data)
        tmp.replace(path)

def generate(c, topology, output, views):
    macro = topology.compile_sensor(c)
    models = dict(topology.rnm(macro))
    if not models and any((output / "rnm").glob("*.sv")):
        raise ValueError("Stale RNM without calibration. Use a fresh BUILD_DIR")
    paths = {
        "mag": (f"mag/{c.name}.mag", lambda: magic(macro)),
        "v": (f"src/{c.name}.v", lambda: verilog(macro)),
        "nl": (f"src/{c.name}.nl.v", lambda: verilog(macro, topology)),
        "lib": (f"lib/{c.name}.lib", lambda: liberty(macro)),
    }
    generated = []
    for view in views:
        path, render = paths[view]
        write_if_changed(output / path, render())
        generated.append(path)

    for path, source in models.items():
        write_if_changed(output / path, source)
        generated.append(path)


if __name__ == "__main__":
    c = load_config("build/config.yaml", "technologies")
    generate(c, TOPOLOGIES["generic-column"], Path("build"), ["mag", "v", "nl", "lib"])
