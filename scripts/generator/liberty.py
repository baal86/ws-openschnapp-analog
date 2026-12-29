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
