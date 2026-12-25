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

    if set(views) != set(paths):
        (output / "manifest.json").unlink(missing_ok=True)
        return

    for path, source in models.items():
        write_if_changed(output / path, source)
        generated.append(path)

    resolved = {
        "name": c.name, "technology": c.family_dir.parent.name,
        "family": c.family, "topology": c.topology,
        "array": {"rows": c.rows, "columns": c.columns, "outputs": c.outputs},
        "layout": {"rotation": c.rotation, "row_select_side": c.row_select_side},
    }
    manifest = {
        "config": resolved,
        "pitch_nm": c.pitch,
        "unrotated_bbox_nm": macro.bbox,
        "files": {path: hashlib.sha256((output / path).read_bytes()).hexdigest()
                  for path in generated},
        "cell_footprints_nm": {role: cell.size for role, cell in c.cells.items()},
        "magic_unit_nm": c.technology.unit_nm,
    }
    write_if_changed(output / "config.resolved.yaml", yaml.safe_dump(resolved, sort_keys=False))
    write_if_changed(output / "manifest.json", json.dumps(manifest, indent=2) + "\n")
