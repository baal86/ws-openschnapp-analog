import numpy as np
from averif import invalid, measure
from averif.measure import TraceWave


def _change(ctx, node, start, stop):
    w = ctx.sim("tran", save=["out", "col", "sel", "bus"]).wave(node)
    if isinstance(w, TraceWave):
        return 0.0
    a, b = start * 1e-6, stop * 1e-6
    if not w.x[0] <= a < b <= w.x[-1] or not np.isfinite(w.y).all():
        raise ValueError("Incomplete readout transient")
    return w.value_at(t=b) - w.value_at(t=a)


@measure(unit="V/V")
def readout_gain(ctx, delay_us: float):
    if not 0 <= delay_us < 5.99:
        return invalid("Sample outside selected interval")
    return _change(ctx, "out", 1.99, 2.01 + delay_us) / -0.02


@measure(unit="V")
def bus_change(ctx, edge: str):
    start = {"selected": 2, "release": 8, "off": 10}[edge]
    return _change(ctx, "bus", start - 0.01, start + 0.02)
