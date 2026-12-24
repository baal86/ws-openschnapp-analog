import numpy as np
from averif import invalid, measure
from averif.measure import TraceWave


def dc_wave(ctx, signal):
    return ctx.sim("dc", save=["col", "Vsense:p"]).wave(signal)


@measure(unit="V/V")
def sf_gain(ctx, voltage: float):
    col = dc_wave(ctx, "col")
    if isinstance(col, TraceWave):
        return 0.0
    if len(col.x) < 3 or not col.x[1] <= voltage <= col.x[-2]:
        return invalid("Incomplete follower sweep")
    slope = np.gradient(col.y, col.x)
    return float(np.interp(voltage, col.x, slope))


@measure(unit="V")
def sf_offset(ctx, voltage: float):
    return voltage - dc_wave(ctx, "col").value_at(t=voltage)


@measure(unit="A")
def current(ctx, voltage: float):
    return dc_wave(ctx, "Vsense:p").value_at(t=voltage)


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


def sample(w, end, width=1):
    t, y = window(w, end - width, end)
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
    if isinstance(run.wave("col"), TraceWave):
        return 0.0
    return _response(run)


def _response(run):
    def drop(node):
        w = run.wave(node)
        return sample(w, 32) - sample(w, 1032)
    return drop("col") - drop("dark")


def _cds_rms(w, aperture, separation):
    # Resolve the fastest oscillation (1 ms separation) with 20 points.
    f = np.arange(0., 20e6 + 1, 50.)
    psd = np.interp(f, w.x, w.y**2)
    h = 2 * np.sin(np.pi * f * separation) * np.sinc(f * aperture)
    return float(np.sqrt(50 * np.sum(psd * h**2)))


@measure(unit="V")
def cds(ctx):
    w = ctx.sim("noise", save=["onoise_spectrum"]).wave("onoise_spectrum")
    if isinstance(w, TraceWave):
        return 0.0
    return _cds_rms(w, 1e-6, 1e-3)


def _check_tap(ctx):
    # A hierarchical Vtap can silently create a new node if Magic loses
    # the label. Require a physical diode cathode and source-follower gate.
    if ctx.design.name != "parax":
        return
    path = ctx.design.root / "../../parax/ip_pixel_nd2ps.sim.spice"
    devices = [line.lower().split() for line in path.read_text().splitlines()]
    diode = any(d[0].startswith("d") and d[2:4] == ["siminj", "diode_nd2ps_03v3"]
                for d in devices if d)
    gate = any(d[0].startswith("x") and d[2] == "siminj" and d[5] == "nfet_03v3"
               for d in devices if len(d) >= 6)
    if not (diode and gate):
        raise ValueError("Extracted siminj must connect diode cathode and follower gate")


@measure(unit="V")
def response_error(ctx, charge_fc: float):
    reference = transient(ctx)
    # The integral of the unit-height PWL pulse is 100 us.
    pulse = ctx.sim("tran", params={"iphoto": charge_fc * 1e-11},
                    save=["rst", "sel", "pd", "dpd", "col", "dark"])
    if isinstance(reference.wave("pd"), TraceWave):
        return 0.0
    _check_tap(ctx)
    calibration = _response(reference)
    response = _response(pulse)
    if calibration <= 0 or response <= 0:
        return invalid("Missing positive photoresponse; check siminj")
    return response - charge_fc * calibration


@measure(unit="V")
def reset_change(ctx, interval: str):
    pd = transient(ctx).wave("pd")
    if isinstance(pd, TraceWave):
        return 0.0
    _check_tap(ctx)
    # 10 ns averages immediately before and after the reset falling edge.
    start, end = {"late": (20, 21), "release": (21, 21.02)}[interval]
    return sample(pd, end, 0.01) - sample(pd, start, 0.01)


@measure(unit="1")
def equivalent_noise(ctx, aperture_us: float, separation_us: float):
    run = transient(ctx)
    w = ctx.sim("noise", save=["onoise_spectrum"]).wave("onoise_spectrum")
    if isinstance(w, TraceWave):
        return 0.0
    _check_tap(ctx)
    calibration = _response(run)
    if calibration <= 0 or w.x[0] > 1 or w.x[-1] < 20e6 or not np.isfinite(w.y).all():
        return invalid("Missing gain or incomplete noise spectrum")
    # Only the noise filter varies. Calibration retains its 1 ms spacing.
    rms = _cds_rms(w, aperture_us * 1e-6, separation_us * 1e-6)
    return rms / calibration * (1e-15 / 1.602176634e-19)
