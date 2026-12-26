import numpy as np
from averif import measure
from averif.measure import TraceWave


@measure(unit="V")
def bus_change(ctx, edge: str):
    start = {"selected": 2, "release": 8, "off": 10}[edge]
    w = ctx.sim("tran", save=["bus"]).wave("bus")
    if isinstance(w, TraceWave):
        return 0.0
    a, b = (start - 0.01) * 1e-6, (start + 0.02) * 1e-6
    if not w.x[0] <= a < b <= w.x[-1] or not np.isfinite(w.y).all():
        raise ValueError("Incomplete switch transient")
    return w.value_at(t=b) - w.value_at(t=a)
