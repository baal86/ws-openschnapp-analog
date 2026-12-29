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
