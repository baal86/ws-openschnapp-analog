import numpy as np
from averif import measure
from averif.measure import TraceWave


@measure(unit="V")
def transfer(ctx, charge_fc: float):
    # One 1 us pulse, 1 nA per fC. Second row starts at 50 us.
    run = ctx.sim("scan", params={"photo": charge_fc * 1e-9}, save=["bus", "ref", "out"])
    out = run.wave("out")
    if isinstance(out, TraceWave):
        return 0.0
    a, b = 57.5e-6, 58.25e-6
    if not out.x[0] <= a < b <= out.x[-1]:
        raise ValueError("Incomplete aperture")
    t = np.r_[a, out.x[(out.x > a) & (out.x < b)], b]
    y = np.interp(t, out.x, out.y)
    return float(np.sum(np.diff(t) * (y[1:] + y[:-1]) / 2) / (b - a))
