import numpy as np

from averif import invalid, measure
from averif.measure import TraceWave


@measure(unit="V")
def settled_swing(ctx):
    run = ctx.sim("tran", save=["sig", "ref", "out"])
    out = run.wave("out")
    if isinstance(out, TraceWave):
        return 0.0

    # Final SIG pulse starts at 85 us and returns at 95.05 us.
    levels = []
    for start, stop, label in ((84e-6, 84.9e-6, "Baseline"),
                               (94e-6, 94.9e-6, "Signal")):
        samples = out.y[(out.x >= start) & (out.x <= stop)]
        if len(samples) < 2 or not np.all(np.isfinite(samples)):
            return invalid(f"Missing or invalid {label.lower()} plateau")
        levels.append(float(np.mean(samples)))
        run.mark_span(start, stop, label=f"{label} = {levels[-1]:.5g} V", on="out")
    return levels[1] - levels[0]
