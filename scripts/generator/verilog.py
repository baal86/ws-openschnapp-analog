def verilog(m, topology=None):
    c = m.config
    lines = [] if topology is not None else ["(* blackbox *)"]
    lines.append(f"module {c.name} (")
    for i,p in enumerate(m.ports):
        bus = f" [{p.width-1}:0]" if p.bus_type else ""
        space = "  " if not p.bus_type else " "
        lines.append(f"   {p.direction}{space}wire{bus} {p.name}" + ("," if i+1<len(m.ports) else ""))
    lines.append(");")
    if topology is not None:
        for name, width in topology.internal_buses(c):
            lines.append(f"    wire [{width-1}:0] {name};")
        lines.append("")
        for role,name,nets in topology.connections(c):
            pins = ", ".join(f".{c.cells[role].pins.get(pin,pin)}({net})" for pin,net in nets.items())
            lines.append(f"    {c.cells[role].name} {name}({pins});")
    lines.append("endmodule")
    return "\n".join(lines)+"\n"
