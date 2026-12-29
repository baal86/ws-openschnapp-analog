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


def _mean(w, start_us, width_us=0.2):
    a, b = start_us * 1e-6, (start_us + width_us) * 1e-6
    if w.x[0] > a or w.x[-1] < b:
        raise ValueError("Incomplete transfer aperture")
    t = np.r_[a, w.x[(w.x > a) & (w.x < b)], b]
    y = np.interp(t, w.x, w.y)
    if not np.isfinite(y).all():
        raise ValueError("Nonfinite transfer aperture")
    return float(np.sum(np.diff(t) * (y[1:] + y[:-1]) / 2) / (b - a))


def _transfer(ctx):
    run = ctx.sim("transfer", save=["out", "ref", "sig"])
    return run.wave("out") - run.wave("ref")


@measure(unit="V/V")
def transfer_gain(ctx, drive: str):
    w = _transfer(ctx)
    if isinstance(w, TraceWave):
        return 0.0
    start, step = {"sig": (18, -0.02), "ref": (28, 0.02), "both": (38, 0.02)}[drive]
    return (_mean(w, start) - _mean(w, 8)) / step


@measure(unit="V")
def tracking_offset(ctx):
    w = _transfer(ctx)
    return 0.0 if isinstance(w, TraceWave) else _mean(w, 8)


@measure(unit="V")
def sample_error(ctx, delay_us: float):
    w = _transfer(ctx)
    if isinstance(w, TraceWave):
        return 0.0
    if not 0 <= delay_us <= 7.75:
        return invalid("Aperture overlaps transition or reference")
    return abs(_mean(w, 10.05 + delay_us) - _mean(w, 18))
