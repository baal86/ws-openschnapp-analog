"""Generic column topology: physical abutment and independent logical connectivity."""
import hashlib
import re
from math import isfinite
from pathlib import Path

import yaml

from .calibration import coefficients
from .config import keys
from .model import Macro, Placement, Port, Access


def compile_sensor(c):
    px, py = c.pitch
    x, y, outputs = c.segment_columns, c.rows, c.outputs
    cells = c.cells
    def require(role, expected):
        if cells[role].size != expected:
            raise ValueError(f"{role}: footprint {cells[role].size} must be {expected}")
    require("pixel", c.pitch)
    bw, bh = cells["bottom"].size
    rw, rh = cells["right"].size
    lw, lh = cells["left"].size
    sw, sh = cells["column_switch"].size
    tw, th = cells["top"].size
    require("bottom", (px, bh))
    require("right", (rw, py))
    require("left", (lw, py))
    require("column_switch", (px, sh))
    require("column_switch_first", (px, sh))
    require("bottom_right", (rw, bh))
    require("bottom_left", (lw, bh))
    for role in ("current_source", "dummy", "sigproc"):
        require(role, (cells[role].size[0], th))
    # Dummy control signals must abut the second column switch.
    require("current_source", (px, th))
    require("dummy", (px, th))
    used = sum(cells[r].size[0] for r in ("current_source", "dummy", "sigproc"))
    remain = x * px - used
    if x < 2 or remain < 0 or remain % tw:
        raise ValueError("Readout segment too narrow or remainder not tileable by top filler")
    width, height = c.columns * px, y * py
    top_y = height + sh
    # Each column line drives every row; each row line spans all output segments.
    # This is an effective per-pixel load, not a characterised RC model.
    keys(c.liberty, "pixel_capacitance_ff max_transition_ns", "liberty")
    pixel_caps = c.liberty["pixel_capacitance_ff"]
    if not isinstance(pixel_caps, dict):
        raise ValueError("liberty.pixel_capacitance_ff must be a mapping")
    keys(pixel_caps, "col_reset col_select row_select", "liberty.pixel_capacitance_ff")

    def input_bus(name, count, bus_type, pixels_per_bit):
        cap = pixel_caps[name]
        if type(cap) not in (int, float) or not isfinite(cap) or cap < 0:
            raise ValueError(f"liberty.pixel_capacitance_ff.{name} must be finite and non-negative")
        return Port(name, count, "input", bus_type=bus_type,
                    capacitance_pf=cap * pixels_per_bit / 1000)

    macro = Macro(c, (-lw, -bh, width+rw, top_y+th), [
        Port("VSS", 1, "inout", "ground"), Port("VDD", 1, "inout", "power"),
        input_bus("col_reset", c.columns, "col_bus", y),
        input_bus("col_select", c.columns, "col_bus", y),
        input_bus("row_select", y, "row_bus", c.columns),
        Port("sf_out", outputs, "inout", bus_type="out_bus"),
        Port("buf_out", outputs, "inout", bus_type="out_bus"),
    ])
    def place(role, name, x0, y0, **kwargs):
        p = Placement(cells[role], name, x0, y0, **kwargs)
        macro.placements.append(p)
        return p
    # Rails preserve existing metal and label geometry, calculated from cell access.
    for net in ("VSS", "VDD"):
        for role, yy in (("bottom", -bh), ("current_source", top_y)):
            a = cells[role].access[net]
            rail = Access(a.layer, (-lw, yy+a.rect[1], width+rw, yy+a.rect[3]))
            macro.shapes.append(rail)
            macro.label(net, rail)
    for o in range(outputs):
        ox = o*x*px
        place("pixel", f"pixel_array_{o}", ox, 0, nx=x, ny=y, dx=px, dy=py, array=True)
        bottom = place("bottom", f"frame_bottom_array_{o}", ox, -bh, nx=x, dx=px, array=True)
        for i in range(x):
            for net in ("col_reset", "col_select"):
                a = bottom.access(net)
                x1,y1,x2,y2 = a.rect
                macro.label(f"{net}[{o*x+i}]", Access(a.layer, (x1+i*px,y1,x2+i*px,y2)))
        place("column_switch_first", f"column_switch_first_{o}", ox, height)
        place("column_switch", f"column_switch_array_{o}", ox+px, height, nx=x-1, dx=px, ix=1, array=True)
        current = place("current_source", f"current_source_{o}", ox, top_y)
        dummy = place("dummy", f"dummy_pixel_{o}", ox+current.cell.size[0], top_y)
        sigproc = place("sigproc", f"sigproc_{o}", dummy.x+dummy.cell.size[0], top_y)
        macro.label(f"sf_out[{o}]", current.access("sf_out"))
        macro.label(f"buf_out[{o}]", sigproc.access("buf_out"))
        if remain:
            # Array index is a name, not a physical distance.
            place("top", f"frame_top_array_{o}", ox+used, top_y, nx=remain//tw,
                  dx=tw, ix=used//px, array=True)

    # Always build both frames, but expose a single access per row.
    for role, x0 in (("left", -lw), ("right", width)):
        boundary = place(role, f"frame_{role}_array", x0, 0,
                         ny=y, dy=py, array=True)
        if role != c.row_select_side:
            continue
        a = boundary.access("row_select")
        x1,y1,x2,y2 = a.rect
        for i in range(y):
            macro.label(f"row_select[{i}]", Access(a.layer, (x1,y1+i*py,x2,y2+i*py)))
    place("bottom_right", "frame_bottom_right", width, -bh)
    place("bottom_left",  "frame_bottom_left" , -lw, -bh)
    return macro


def internal_buses(c):
    return (("dummy", c.outputs), ("col", c.columns))


def connections(c):
    """Yield the schematic instances independently of physical placement."""
    x = c.segment_columns
    for o in range(c.outputs):
        b = o*x
        v = {"vdd": "VDD", "vss": "VSS"}
        sf, dummy = f"sf_out[{o}]", f"dummy[{o}]"
        yield "sigproc", f"sigproc_{o}", dict(v, REF=dummy, SIG=sf, OUTP=f"buf_out[{o}]")
        yield "current_source", f"current_source_{o}", dict(v, src_a=sf, src_b=dummy)
        yield "dummy", f"dummy_pixel_{o}", dict(v, dummy=dummy, signal=sf, col_reset=f"col_reset[{b+1}]", col_select=f"col_select[{b+1}]")
        for i in range(x):
            for j in range(c.rows):
                yield "pixel", f"pixel_{o}_{i}_{j}", dict(v, col_reset=f"col_reset[{b+i}]", row_select=f"row_select[{j}]", col=f"col[{b+i}]", col_select=f"col_select[{b+i}]")
        for i in range(x):
            role = "column_switch" if i else "column_switch_first"
            name = f"column_switch_{o}_{i}" if i else f"column_switch_first_{o}"
            yield role, name, dict(v, bus=sf, col=f"col[{b+i}]", col_select=f"col_select[{b+i}]", col_reset=f"col_reset[{b+i}]")


def rnm(m):
    """Render the simulation-only model and its standalone testbench together."""
    c = m.config
    path = c.family_dir / "rnm.yaml"
    payload = path.read_bytes()
    doc = yaml.safe_load(payload)
    values = dict(NAME=c.name, ROWS=c.rows, COLS=c.columns, OUTPUTS=c.outputs,
                  **coefficients(doc))
    header = (f"// rnm.yaml SHA256 {hashlib.sha256(payload).hexdigest()}\n"
              f"// Calibration inputs SHA256 {doc['inputs_sha256']}\n")
    for name, suffix in (("model.sv", "rnm.sv"), ("tb.sv", "rnm_tb.sv")):
        template = Path(__file__).with_name("rnm") / (name + ".in")
        source = re.sub(r"@(\w+)@", lambda m: str(values[m[1]]), template.read_text())
        yield f"rnm/{c.name}.{suffix}", header + source
