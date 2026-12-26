import numpy as np
from averif import measure
from averif.measure import TraceWave


def _scan(ctx, charge_fc, signal):
    # One 1 us pulse, 1 nA per fC. All checks share the same two waveforms.
    run = ctx.sim("scan", params={"photo": charge_fc * 1e-9}, save=["sf_out", "buf_out"])
    return run.wave(signal)


def _late(wave):
    # Last microsecond of the illuminated row, 9–10 us after its selection.
    if wave.x[0] > 49.99e-6 or wave.x[-1] < 60e-6:
        raise ValueError("Incomplete row transition")
    return float(np.interp(np.linspace(59e-6, 60e-6, 101), wave.x, wave.y).mean())


@measure(unit="V")
def transfer(ctx, charge_fc: float, signal: str):
    wave = _scan(ctx, charge_fc, signal)
    return 0.0 if isinstance(wave, TraceWave) else _late(wave)


def _settling(ctx, charge_fc, signal):
    wave = _scan(ctx, charge_fc, signal)
    if isinstance(wave, TraceWave):
        return 0.0, 0.0
    start = np.interp(49.99e-6, wave.x, wave.y)
    step = _late(wave) - start
    if not np.isfinite(step) or step == 0:
        raise ValueError("Invalid full-scale transition")
    # Normalize either polarity to a rising 0–1 transition.
    progress = (wave.y - start) / step

    def crossing(fraction):
        i = np.flatnonzero((wave.x >= 50e-6) & (progress >= fraction))[0]
        return np.interp(fraction, progress[i-1:i+1], wave.x[i-1:i+1])

    rate = 0.2 * abs(step) / (crossing(0.30) - crossing(0.10))
    tail = (crossing(0.95) - crossing(0.75)) / np.log(5)
    return float(rate), float(tail)


@measure(unit="V/s")
def slew(ctx, charge_fc: float, signal: str):
    return _settling(ctx, charge_fc, signal)[0]


@measure(unit="s")
def tau(ctx, charge_fc: float, signal: str):
    return _settling(ctx, charge_fc, signal)[1]
