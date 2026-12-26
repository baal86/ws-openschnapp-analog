"""Fit the selected, loaded readout path from nominal extracted SPICE scans.

Both topologies share the RNM_TRANSFER bus fit, which includes the pixel, column switch, mirror and capacitive loads.
The bus coefficients are not intrinsic source-follower transistor parameters.
"""
import numpy as np


def dynamics(time_us, step_v, measured_drop_v):
    """Fit one slew limit and one tail time constant across all nonzero charges.

    Rows are sample times, columns are charges. The RNM's settle() uses the
    same law. Slew until the remaining error is slew_v_us * tau_us, then
    decay exponentially. Small signals start directly in the exponential.
    """
    elapsed_us = time_us[:, None]
    best_rate, best_tau = 1., 1.
    for span in (100, 2, 1.1, 1.015):
        factors = np.geomspace(1/span, span, 17)
        best_loss = np.inf
        # Preserve the search order. Each rate tries taus around the latest best.
        for rate in best_rate * factors:
            for tau in best_tau * factors:
                slew_us = np.maximum(0, step_v/rate - tau)
                remaining_v = step_v - rate * np.minimum(elapsed_us, slew_us)
                tail_us = np.maximum(0, elapsed_us - slew_us)
                predicted_drop_v = step_v - remaining_v * np.exp(-tail_us/tau)
                loss = np.mean((predicted_drop_v - measured_drop_v)**2)
                if loss < best_loss:
                    best_loss, best_rate, best_tau = loss, rate, tau
    return best_rate, best_tau, np.sqrt(best_loss)


def fit(data, charge_fc, time_us, *, linear_max_fc):
    """Columns are injected charges starting at zero. Return fit
    parameters (V, fC, µs) and voltage residuals in mV.
    """
    # calibrate_rnm.samples stacks aperture means (bus, ref, out)
    # above the first 4 µs of bus samples. Anchor the DC curve at zero charge.
    q = np.asarray(charge_fc)
    bus_v = data[0]
    dark_v = bus_v[0]
    if not np.all(np.diff(bus_v) < 0):
        raise ValueError("Expected decreasing bus")
    basis = np.column_stack((q, -q**2))
    drop_v_fc, curve_v_fc2 = np.linalg.lstsq(basis, dark_v - bus_v, rcond=None)[0]
    fitted_bus_v = dark_v - drop_v_fc*q + curve_v_fc2*q**2

    # Subtract each transient from the zero-charge trace at the same time to remove
    # common switching feedthrough. Fit the drop toward the aperture curve.
    traces_v = data[3:]
    measured_drop_v = traces_v[:, :1] - traces_v[:, 1:]
    step_v = dark_v - fitted_bus_v[1:]
    rate, tau, rms = dynamics(time_us, step_v, measured_drop_v)
    sf = dict(parameters=dict(dark_v=dark_v, drop_v_per_fc=drop_v_fc,
                              curvature_v_per_fc2=curve_v_fc2,
                              slew_v_per_us=rate, settling_tau_us=tau),
              residuals_mv=dict(aperture_max=1000*max(abs(fitted_bus_v-bus_v)),
                                differential_step_rms=1000*rms))

    # Below clipping: out - ref = gain * (ref - bus) + offset.
    # Use measured REF for fitting, then the fixed dark REF used in the RNM.
    ref_v, out_v = data[1:3]
    linear = q <= linear_max_fc
    gain, offset_v = np.polyfit(ref_v[linear]-bus_v[linear], out_v[linear]-ref_v[linear], 1)
    clip_v = out_v[-2:].mean()
    if not (gain > 0 and out_v[linear].max() < clip_v
            and abs(out_v[-1]-out_v[-2]) < .01 * (clip_v-out_v[0])
            and ref_v[-2]+gain*(ref_v[-2]-bus_v[-2])+offset_v > clip_v):
        raise ValueError("Expected decreasing bus and resolved upper clipping plateau")
    fitted_out_v = np.minimum(clip_v, ref_v[0]+gain*(ref_v[0]-fitted_bus_v)+offset_v)
    buf = dict(parameters=dict(dummy_reference_v=ref_v[0], differential_gain_v_per_v=gain,
                               output_offset_v=offset_v, upper_clip_v=clip_v),
               residuals_mv=dict(aperture_max=1000*max(abs(fitted_out_v-out_v))))
    return sf, buf
