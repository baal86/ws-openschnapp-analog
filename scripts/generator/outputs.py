"""Render selected views and record complete builds in the manifest."""
import hashlib
import json

import yaml

from .renderers import magic, verilog, liberty
from .staging import stage, write_if_changed


def generate(c, topology, output, views):
    macro = topology.compile_sensor(c)
    models = dict(topology.rnm(macro))
    if not models and any((output / "rnm").glob("*.sv")):
        raise ValueError("Stale RNM without calibration. Use a fresh BUILD_DIR")
    stage(c, output)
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