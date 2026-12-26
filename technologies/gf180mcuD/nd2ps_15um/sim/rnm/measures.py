import numpy as np
from averif import measure
from averif.measure import TraceWave


def _scan(ctx, charge_fc):
    # One 1 us pulse, 1 nA per fC. Second row starts at 50 us.
    return ctx.sim("scan", params={"photo": charge_fc * 1e-9}, save=["sf_out", "buf_out"])


@measure(unit="V")
def buf_out_transfer(ctx, charge_fc: float):
    buf_out = _scan(ctx, charge_fc).wave("buf_out")
    if isinstance(buf_out, TraceWave):
        return 0.0
    a, b = 57.5e-6, 58.25e-6
    if not buf_out.x[0] <= a < b <= buf_out.x[-1]:
        raise ValueError("Incomplete aperture")
    t = np.r_[a, buf_out.x[(buf_out.x > a) & (buf_out.x < b)], b]
    y = np.interp(t, buf_out.x, buf_out.y)
    return float(np.sum(np.diff(t) * (y[1:] + y[:-1]) / 2) / (b - a))


def _settling(ctx, charge_fc):
    """Measure full-scale falling slew (V/s) and tail time constant (s)."""
    wave = _scan(ctx, charge_fc).wave("sf_out")
    if isinstance(wave, TraceWave):
        return 0.0, 0.0
    t, sf_out = wave.x, wave.y
    if t[0] > 49.99e-6 or t[-1] < 60e-6:
        raise ValueError("Incomplete full-scale transition")
    start = np.interp(49.99e-6, t, sf_out)
    final = np.interp(np.linspace(59e-6, 60e-6, 101), t, sf_out).mean()
    drop = start - final
    if drop <= 0:
        raise ValueError("Expected a falling full-scale sf_out transition")

    def crossing(fraction):
        level = start - fraction * drop
        i = np.flatnonzero((t >= 50e-6) & (sf_out <= level))[0]
        return np.interp(level, [sf_out[i], sf_out[i-1]], [t[i], t[i-1]])

    slew = 0.2 * drop / (crossing(0.30) - crossing(0.10))
    # In the exponential tail, remaining error falls from 25% to 5%.
    tau = (crossing(0.95) - crossing(0.75)) / np.log(5)
    return float(slew), float(tau)


@measure(unit="V/s")
def sf_out_slew(ctx, charge_fc: float):
    return _settling(ctx, charge_fc)[0]


@measure(unit="s")
def sf_out_tau(ctx, charge_fc: float):
    return _settling(ctx, charge_fc)[1]
