def _header(macro):
    lines = [f"module {macro.config.name} ("]
    for i, port in enumerate(macro.ports):
        bus = f" [{port.width-1}:0]" if port.bus_type else ""
        space = " " if port.bus_type else "  "
        comma = "," if i + 1 < len(macro.ports) else ""
        lines.append(f"   {port.direction}{space}wire{bus} {port.name}{comma}")
    lines.append(");")
    return lines


def blackbox(macro):
    return "\n".join(["(* blackbox *)", *_header(macro), "endmodule", ""])


def netlist(macro, topology):
    c = macro.config
    lines = _header(macro)
    for name, width in topology.internal_buses(c):
        lines.append(f"    wire [{width-1}:0] {name};")
    lines.append("")
    for role, name, nets in topology.connections(c):
        pins = ", ".join(f".{c.cells[role].pins.get(pin, pin)}({net})" for pin, net in nets.items())
        lines.append(f"    {c.cells[role].name} {name}({pins});")
    lines.append("endmodule")
    return "\n".join(lines) + "\n"
