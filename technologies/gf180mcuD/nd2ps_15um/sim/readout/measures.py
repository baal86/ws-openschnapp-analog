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


def _scan(ctx, dwell_us, charge_fc):
    # Hold the second row for a late reference even for shorter dwell times.
    return ctx.sim("scan", params={"step_s": dwell_us * 1e-6, "photo": charge_fc * 1e-9},
                   save=["out", "ref", "bus", "pd", "dpd"])


def _mean(w, start_us, width_us):
    a, b = start_us * 1e-6, (start_us + width_us) * 1e-6
    if not w.x[0] <= a < b <= w.x[-1]:
        raise ValueError("Incomplete scan aperture")
    t = np.r_[a, w.x[(w.x > a) & (w.x < b)], b]
    y = np.interp(t, w.x, w.y)
    if not np.isfinite(y).all():
        raise ValueError("Nonfinite scan waveform")
    return float(np.sum(np.diff(t) * (y[1:] + y[:-1]) / 2) / (b - a))


@measure(unit="V")
def scan_sample(ctx, dwell_us: float, charge_fc: float, aperture_us: float, result: str):
    run = _scan(ctx, dwell_us, charge_fc)
    out = run.wave("out")
    if isinstance(out, TraceWave):
        return 0.0
    if not 0 < aperture_us < dwell_us / 4 or not 0 < dwell_us <= 10:
        return invalid("Aperture must fit inside the last D=4 clock")
    row = 30 + 2 * dwell_us
    sample = _mean(out, row + 0.75 * dwell_us, aperture_us)
    if result == "out":
        return sample
    return abs(sample - _mean(out, row + 9, 1))


@measure(unit="V")
def rail_margin(ctx, dwell_us: float, charge_fc: float):
    run = _scan(ctx, dwell_us, charge_fc)
    if isinstance(run.wave("out"), TraceWave):
        return 0.0
    late = 30 + 2 * dwell_us + 9
    ref = _mean(run.wave("ref"), late, 1)
    bus = _mean(run.wave("bus"), late, 1)
    ideal = ref + 10 * (ref - bus)
    return min(ideal, ctx.param("vdd") - ideal)


@measure(unit="V")
def dark_readout(ctx, dwell_us: float, signal: str):
    run = _scan(ctx, dwell_us, 0)
    pd = run.wave("pd")
    if isinstance(pd, TraceWave):
        return 0.0
    row = 30 + 2 * dwell_us
    strobe = row + 0.75 * dwell_us
    if signal == "row_change":
        out = run.wave("out")
        return _mean(out, strobe, 0.25) - _mean(out, strobe - dwell_us, 0.25)
    if signal == "pd_step":
        # Bracket the 10 ns row transition with 10 ns means.
        return _mean(pd, row + 0.01, 0.01) - _mean(pd, row - 0.01, 0.01)
    if signal == "pd_delta":
        return _mean(pd, strobe, 0.25) - _mean(run.wave("dpd"), strobe, 0.25)
    return _mean(run.wave(signal), strobe, 0.25)


@measure(unit="V")
def dark_corrected(ctx, dwell_us: float, charge_fc: float, aperture_us: float, result: str):
    # Same row, timing and reset history in two deterministic runs.
    out = _scan(ctx, dwell_us, charge_fc).wave("out")
    dark = _scan(ctx, dwell_us, 0).wave("out")
    if isinstance(out, TraceWave):
        return 0.0
    row = 30 + 2 * dwell_us
    strobe = row + 0.75 * dwell_us
    delta = _mean(out, strobe, aperture_us) - _mean(dark, strobe, aperture_us)
    if result == "response":
        return delta
    late = _mean(out, row + 9, 1) - _mean(dark, row + 9, 1)
    return delta - late


@measure(unit="V")
def raw_sample(ctx, charge_fc: float):
    run = ctx.sim("scan", tb="raw", params={"step_s": 10e-6, "photo": charge_fc*1e-9},
                  save=["bus", "pd", "unloaded"])
    bus = run.wave("bus")
    if isinstance(bus, TraceWave):
        return 0.0
    return _mean(bus, 57.5, 0.75)
