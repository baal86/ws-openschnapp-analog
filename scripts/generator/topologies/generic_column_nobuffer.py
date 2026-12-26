"""Raw-only column with mirror B unloaded."""
from ..calibration import render_rnm
from .generic_column import column_layout, segment_connections


def compile_sensor(c):
    return column_layout(c, buffered=False)


def internal_buses(c):
    return (("unused_b", c.outputs), ("col", c.columns))


def connections(c):
    """Yield the schematic instances independently of physical placement."""
    for o in range(c.outputs):
        v = {"vdd": "VDD", "vss": "VSS"}
        sf, unused_b = f"sf_out[{o}]", f"unused_b[{o}]"
        yield "current_source", f"current_source_{o}", dict(v, src_a=sf, src_b=unused_b)
        yield from segment_connections(c, o, sf, v)


def rnm(m):
    return render_rnm(m.config, "sf_out")
