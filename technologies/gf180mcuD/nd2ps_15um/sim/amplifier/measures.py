import numpy as np

from averif import invalid, measure
from averif.measure import TraceWave


@measure(unit="V/V")
def dc_gain(ctx, analysis: str, vin_lo: float, vin_hi: float):
    run = ctx.sim(analysis, save=["out"])
    out = run.wave("out")

    if isinstance(out, TraceWave):
        return 0.0

    if not out.x[0] <= vin_lo < vin_hi <= out.x[-1]:
        return invalid("gain interval outside DC sweep")

    gain = (out.value_at(t=vin_hi) - out.value_at(t=vin_lo)) / (vin_hi - vin_lo)
    run.mark_span(vin_lo, vin_hi, label=f"Gain = {gain:.4g} V/V", on="out")
    return gain


@measure(unit="V")
def linear_range(ctx, analysis: str, nominal_gain: float,
                 tolerance: float, anchor: float, result: str):
    run = ctx.sim(analysis, save=["out"])
    out = run.wave("out")

    if isinstance(out, TraceWave):
        return 0.0

    vin, vout = out.x, out.y
    if len(vin) < 2 or not np.all(np.diff(vin) > 0):
        return invalid("invalid DC sweep")
    if not vin[0] <= anchor < vin[-1]:
        return invalid("anchor outside DC sweep")

    gain = np.diff(vout) / np.diff(vin)
    good = np.isfinite(gain) & (np.abs(gain / nominal_gain - 1) <= tolerance)

    # Find the contiguous linear interval around the intended operating point.
    lo = hi = int(np.searchsorted(vin, anchor, side="right") - 1)
    if not good[lo]:
        return invalid("gain outside tolerance at operating point")

    while lo > 0 and good[lo - 1]:
        lo -= 1
    while hi + 1 < len(good) and good[hi + 1]:
        hi += 1

    vin_lo, vin_hi = float(vin[lo]), float(vin[hi + 1])

    return {"min": vin_lo, "max": vin_hi}[result]
