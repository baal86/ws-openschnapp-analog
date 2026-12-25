"""Least-squares transfer and slew fitting. Only used during calibration."""
import numpy as np


def dynamics(time_us, step, measured):
    """Coarse-to-fine least squares for the same slew/one-pole law as settle()."""
    t = time_us[:, None]
    rate, tau = 1., 1.
    for span in (100, 2, 1.1, 1.015):
        factors = np.geomspace(1/span, span, 17)
        best = np.inf
        for r in rate * factors:
            for a in tau * factors:
                linear = np.maximum(0, step/r - a)
                remaining = (step - r*np.minimum(t, linear)) * np.exp(-np.maximum(0, t-linear)/a)
                loss = np.mean((step - remaining - measured)**2)
                if loss < best:
                    best, rate, tau = loss, r, a
    return rate, tau, np.sqrt(best)


def fit(data, charge_fc, time_us, *, raw_only, linear_max_fc=None):
    q = np.asarray(charge_fc)
    bus = data[0]
    dark = bus[0]
    gain, curve = np.linalg.lstsq(np.column_stack((q, -q**2)), dark-bus, rcond=None)[0]
    raw = dark - gain*q + curve*q**2
    if not np.all(np.diff(bus) < 0):
        raise ValueError("Expected decreasing bus")
    waves = data[1 if raw_only else 3:]
    rate, tau, rms = dynamics(time_us, dark-raw[1:], waves[:, :1]-waves[:, 1:])
    params = dict(dark_v=dark, drop_v_fc=gain, curve_v_fc2=curve, rate_v_us=rate, tau_us=tau)
    errors = dict(raw_max=1000*max(abs(raw-bus)), differential_step_rms=1000*rms)
    if raw_only:
        return params, errors
    ref, out = data[1:3]
    # Fit below the knee. Require two high-charge points on a flat plateau.
    linear = q <= linear_max_fc
    slope, offset = np.polyfit(ref[linear]-bus[linear], out[linear]-ref[linear], 1)
    clip = out[-2:].mean()
    if not (slope > 0 and out[linear].max() < clip
            and abs(out[-1]-out[-2]) < .01 * (clip-out[0])
            and ref[-2]+slope*(ref[-2]-bus[-2])+offset > clip):
        raise ValueError("Expected decreasing bus and resolved upper clipping plateau")
    buffered = np.minimum(clip, ref[0]+slope*(ref[0]-raw)+offset)
    params.update(ref_v=ref[0], gain=slope, offset_v=offset, clip_v=clip)
    errors["out_max"] = 1000*max(abs(buffered-out))
    return params, errors
