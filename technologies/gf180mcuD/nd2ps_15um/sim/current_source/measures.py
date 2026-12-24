import numpy as np
from averif.measure import TraceWave
from averif import invalid, measure

@measure(unit="A")
def sink_current(ctx, branch: str, voltage: float):
    run = ctx.sim("dc", save=["VIA:p", "VIB:p"])
    return run.wave(branch).value_at(t=voltage)

@measure(unit="ohm")
def output_impedance(ctx, frequency: float):
    run = ctx.sim("ac", save=["vmir", "VIA:p"])
    return abs(run.wave("vmir") / run.wave("VIA:p")).value_at(f=frequency)


@measure(unit="A")
def branch_delta(ctx, voltage: float):
    run = ctx.sim("dc", save=["VIA:p", "VIB:p"])
    return (run.wave("VIA:p") - run.wave("VIB:p")).value_at(t=voltage)


@measure(unit="V")
def compliance(ctx, branch: str):
    w = ctx.sim("dc", save=["VIA:p", "VIB:p"]).wave(branch)
    if isinstance(w, TraceWave):
        return 0.0
    stop = np.searchsorted(w.x, 2.5 + 1e-9)
    current = w.y[:stop]
    if not stop or not np.isclose(w.x[stop - 1], 2.5) or not np.isfinite(current).all():
        return invalid("Incomplete or nonfinite compliance sweep")
    outside = np.flatnonzero((current < 0.9e-6) | (current > 1.1e-6))
    first = outside[-1] + 1 if outside.size else 0
    if first == stop:
        return 0.0  # No compliant span ending at 2.5 V.
    return float(w.x[stop - 1] - w.x[first])
