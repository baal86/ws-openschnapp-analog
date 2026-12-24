"""Render compiled macro views without duplicating architecture calculations."""
import hashlib
import re
from pathlib import Path

import yaml

from .calibration import coefficients
from .nd2ps import connections


def magic(m):
    c = m.config
    a,b,d,e = {0:(1,0,0,1),90:(0,-1,1,0),180:(-1,0,0,-1),270:(0,1,-1,0)}[c.rotation]
    x1,y1,x2,y2 = m.bbox
    corners = [(a*x+b*y,d*x+e*y) for x in (x1,x2) for y in (y1,y2)]
    ox,oy = -min(x for x,y in corners),-min(y for x,y in corners)
    u = c.technology.units
    def coords(*values):
        return " ".join(str(u(v)) for v in values)
    def rect(r):
        x1,y1,x2,y2 = r
        q = [(a*x+b*y+ox,d*x+e*y+oy) for x in (x1,x2) for y in (y1,y2)]
        return coords(min(x for x,y in q),min(y for x,y in q),max(x for x,y in q),max(y for x,y in q))
    lines = ["magic", f"tech {c.technology.name}", "timestamp 0"]
    layer = None
    for shape in m.shapes:
        if shape.layer != layer:
            lines.append(f"<< {shape.layer} >>")
            layer = shape.layer
        lines.append(f"rect {rect(shape.rect)}")
    for p in m.placements:
        lines.append(f"use {p.cell.name} {p.name}")
        if p.array:
            lines.append(f"array {p.ix} {p.ix+p.nx-1} {u(p.dx)} {p.iy} {p.iy+p.ny-1} {u(p.dy)}")
        lines.extend(["timestamp 0",
                      f"transform {a} {b} {u(a*p.x+b*p.y+ox)} {d} {e} {u(d*p.x+e*p.y+oy)}",
                      f"box 0 0 {coords(*p.cell.size)}"])
    lines.append("<< labels >>")
    for i,(p,net) in enumerate(m.port_bits(),1):
        direction = "default" if p.use != "signal" else ("bidirectional" if p.direction == "inout" else p.direction)
        for access in m.pins[net]:
            lines.extend([f"flabel {access.layer} s {rect(access.rect)} 0 FreeSans 10 {c.rotation} 0 0 {net}",
                          f"port {i} nsew {p.use} {direction}"])
    lines.extend(["<< properties >>", f"string FIXED_BBOX {rect(m.bbox)}", "<< end >>"])
    return "\n".join(lines)+"\n"


def verilog(m, structural=False):
    c = m.config
    lines = [] if structural else ["(* blackbox *)"]
    lines.append(f"module {c.name} (")
    for i,p in enumerate(m.ports):
        bus = f" [{p.width-1}:0]" if p.bus_type else ""
        space = "  " if not p.bus_type else " "
        lines.append(f"   {p.direction}{space}wire{bus} {p.name}" + ("," if i+1<len(m.ports) else ""))
    lines.append(");")
    if structural:
        lines.extend([f"    wire [{c.outputs-1}:0] dummy;", f"    wire [{c.columns-1}:0] col;", ""])
        for role,name,nets in connections(c):
            pins = ", ".join(f".{c.cells[role].pins.get(pin,pin)}({net})" for pin,net in nets.items())
            lines.append(f"    {c.cells[role].name} {name}({pins});")
    lines.append("endmodule")
    return "\n".join(lines)+"\n"


def liberty(m):
    c = m.config
    l = c.liberty
    lines = [f"library ({c.name}) {{", "delay_model : table_lookup;",
             'time_unit : "1ns";', 'voltage_unit : "1V";', 'current_unit : "1mA";',
             'pulling_resistance_unit : "1kohm";', "capacitive_load_unit (1, pf);"]
    for net in ("VDD","VSS"):
        lines.append(f"voltage_map ({net}, {c.supplies[net]});")
    bus_types = {}
    for p in m.ports:
        if p.bus_type:
            bus_types[p.bus_type] = p.width
    for bus,width in bus_types.items():
        lines.extend([f"type ({bus}) {{", "  base_type : array;", "  data_type : bit;",
                      f"  bit_width : {width};", f"  bit_from : {width-1};",
                      "  bit_to : 0;", "  downto : true;", "}"])
    lines.extend([f"cell ({c.name}) {{", "    dont_touch : true;", "    dont_use : true;"])
    ports = {p.name:p for p in m.ports}
    for name in ("VDD","VSS"):
        p = ports[name]
        lines.extend([f"pg_pin ({name}) {{", f"  pg_type : primary_{p.use};",
                      f"  voltage_name : {name};", "}"])
    for p in m.ports:
        if not p.bus_type:
            continue
        lines.extend([f"bus ({p.name}) {{", f"  bus_type : {p.bus_type};",
                      f"  direction : {p.direction};"])
        if p.direction == "input":
            if p.capacitance_pf is None:
                raise ValueError(f"Missing input capacitance for port {p.name}")
            lines.extend([f"  capacitance : {p.capacitance_pf:.9g}; /* estimated pF per bit */",
                          f"  max_transition : {l['max_transition_ns']};"])
        else:
            lines.append("  capacitance : 0.0;")
        lines.append("}")
    lines.extend(["}", "}"])
    return "\n".join(lines)+"\n"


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
