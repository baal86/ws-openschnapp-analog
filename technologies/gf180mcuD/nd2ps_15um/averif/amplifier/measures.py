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


def _step(ctx, analysis, result):
    run = ctx.sim(analysis, save=["sig", "out"])
    wave = run.wave("out")
    if isinstance(wave, TraceWave):
        return 0.0

    # Skip startup. PULSE returns after 50 ns rise + 5 us width.
    t, y = wave.x, wave.y
    if len(t) < 2 or t[0] > 10e-6 or t[-1] < 19.99e-6 or not np.isfinite(y).all():
        return invalid("incomplete or nonfinite transient")
    edges = []
    levels = []
    for start, stop in ((10e-6, 15.05e-6), (15.05e-6, 20e-6)):
        mask = (t >= start) & (t < stop)
        tail = y[mask & (t >= stop - 0.5e-6)]
        if len(tail) < 2:
            return invalid("missing plateau")
        edges.append((t[mask], y[mask]))
        levels.append(float(np.median(tail)))

    # The first input edge falls, so the inverter output rises first.
    if analysis == "tran_follower":
        edges.reverse()
        levels.reverse()
    hi, lo = levels
    swing = hi - lo
    if swing <= 0:
        return invalid("no output step in expected direction")
    if result == "swing":
        return swing
    if result == "overshoot":
        return max(0.0, float(edges[0][1].max()) - hi) / swing
    if result == "undershoot":
        return max(0.0, lo - float(edges[1][1].min())) / swing

    rising = result == "rise"
    x, v = edges[0 if rising else 1]
    progress = ((v - lo) if rising else (hi - v)) / swing
    times = []
    for threshold in (0.1, 0.9):
        hits = np.flatnonzero(progress >= threshold)
        if not len(hits) or hits[0] == 0:
            return invalid("missing slew crossing")
        i = hits[0]
        times.append(np.interp(threshold, progress[i-1:i+1], x[i-1:i+1]))
    run.mark_span(*times, label=result, on="out")
    return float(0.8 * swing / (times[1] - times[0]))


@measure(unit="V")
def step_swing(ctx, analysis: str):
    return _step(ctx, analysis, "swing")


@measure(unit="V/V")
def step_excursion(ctx, analysis: str, result: str):
    return _step(ctx, analysis, result)


@measure(unit="V/s")
def step_slew(ctx, analysis: str, result: str):
    return _step(ctx, analysis, result)


@measure(unit="V")
def follower_offset(ctx, bias: float):
    out = ctx.sim("dc_follower", save=["out"]).wave("out")
    if isinstance(out, TraceWave):
        return 0.0
    if not out.x[0] <= bias <= out.x[-1]:
        return invalid("Bias outside sweep")
    return out.value_at(t=bias) - bias


@measure(unit="V")
def aperture_error(ctx, delay_us: float):
    run = ctx.sim("tran_follower", save=["sig", "out"])
    out = run.wave("out")
    if isinstance(out, TraceWave):
        return 0.0
    # Second falling and rising edges. Include DC offset in the error.
    worst = 0.0
    for edge, target in ((10.05, 0.75), (15.10, 1.0)):
        start = (edge + delay_us) * 1e-6
        stop = start + 100e-9
        if out.x[0] > start or out.x[-1] < stop or delay_us < 0 or delay_us > 4.8:
            return invalid("Invalid or incomplete aperture")
        t = np.r_[start, out.x[(out.x > start) & (out.x < stop)], stop]
        y = np.interp(t, out.x, out.y)
        if not np.isfinite(y).all():
            return invalid("Nonfinite aperture")
        worst = max(worst, float(np.max(abs(y - target))))
    return worst
