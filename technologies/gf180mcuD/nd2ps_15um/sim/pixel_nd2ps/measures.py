import numpy as np
from averif import invalid, measure
from averif.measure import TraceWave


@measure(unit="V")
def dc(ctx, signal: str, voltage: float):
    run = ctx.sim("dc", save=["col", "Vsense:p"])
    return run.wave(signal).value_at(t=voltage)


@measure(unit="A")
def current(ctx, signal: str, voltage: float):
    run = ctx.sim("dc", save=["col", "Vsense:p"])
    return run.wave(signal).value_at(t=voltage)


def transient(ctx):
    return ctx.sim("tran", save=["rst", "sel", "pd", "dpd", "col", "dark"])


def window(w, start, stop):
    # Times in microseconds. Include interpolated endpoints on adaptive grids.
    a, b = start * 1e-6, stop * 1e-6
    if w.x[0] > a or w.x[-1] < b - 1e-15:
        raise ValueError("Incomplete transient")
    t = np.r_[a, w.x[(w.x > a) & (w.x < b)], b]
    y = np.interp(t, w.x, w.y)
    if not np.all(np.isfinite(y)):
        raise ValueError("Nonfinite transient")
    return t, y


def sample(w, end):
    t, y = window(w, end - 1, end)
    return float(np.sum(np.diff(t) * (y[1:] + y[:-1]) / 2) / (t[-1] - t[0]))


@measure(unit="s")
def settling(ctx, phase: str):
    run = transient(ctx)
    node, start, end, tol = {
        "reset": ("pd", 1, 21, 0.025),
        "reference": ("col", 22, 32, 0.001),
        "signal": ("col", 1022, 1032, 0.001),
    }[phase]
    w = run.wave(node)
    if isinstance(w, TraceWave):
        return 0.0
    target = sample(w, end)
    t, y = window(w, start, end)
    if target - y[0] < 0.2:
        return invalid("Missing rising transition")
    outside = np.flatnonzero(abs(y - target) > tol)
    i = outside[-1] + 1
    if i == len(t) or t[i] > (end - 1) * 1e-6:
        return invalid("Unsettled during sample aperture")
    run.mark_span(t[i], t[-1], label=f"Within {tol*1000:g} mV", on=node)
    return float(t[i] - t[0])


@measure(unit="V")
def gain(ctx):
    run = transient(ctx)
    col, dark = run.wave("col"), run.wave("dark")
    if isinstance(col, TraceWave):
        return 0.0
    def difference(w):
        return sample(w, 32) - sample(w, 1032)
    return difference(col) - difference(dark)


@measure(unit="V")
def cds(ctx):
    w = ctx.sim("noise", save=["onoise_spectrum"]).wave("onoise_spectrum")
    if isinstance(w, TraceWave):
        return 0.0
    # Interpolate PSD onto a grid resolving the 1 kHz CDS comb.
    f = np.arange(0., 20e6 + 1, 50.)
    psd = np.interp(f, w.x, w.y**2)
    h = 2 * np.sin(np.pi * f * 1e-3) * np.sinc(f * 1e-6)
    return float(np.sqrt(50 * np.sum(psd * h**2)))
