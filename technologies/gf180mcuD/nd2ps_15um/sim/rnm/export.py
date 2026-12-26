"""Export the loaded bus and buffer voltages measured by RNM_TRANSFER."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from averif.labels import get_label
from averif.sim.raw import read_raw
from averif.store.runs import RunStore
from generator.calibration import validate
from spec import CHARGE_FC


def settling(t, bus, final):
    """Measure the full-scale falling step. Time is in µs relative to row select."""
    start = np.interp(-0.01, t, bus)
    drop = start - final
    if drop <= 0:
        raise ValueError("Expected a falling full-scale bus transition")

    def crossing(fraction):
        level = start - fraction * drop
        i = np.flatnonzero((t >= 0) & (bus <= level))[0]
        return np.interp(level, [bus[i], bus[i-1]], [t[i], t[i-1]])

    slew = 0.2 * drop / (crossing(0.30) - crossing(0.10))
    # In the exponential tail, remaining error falls from 25% to 5%.
    tau = (crossing(0.95) - crossing(0.75)) / np.log(5)
    return float(slew), float(tau)


root = Path("sim/rnm/store").resolve()
store = RunStore(root)
rows = pd.read_parquet(get_label(root, "parax") / "results.parquet").sort_values("cond.charge_fc")
if rows["cond.charge_fc"].tolist() != CHARGE_FC or not rows.status.eq("ok").all():
    raise ValueError("Incomplete RNM transfer sweep")

transfer = []
for charge, sims in zip(CHARGE_FC, rows.sims):
    record = store.lookup(sims[0])
    raw = read_raw(record.raw_dir / "scan.raw")
    t = raw["x"] * 1e6 - 50
    bus, out = (raw["signals"][f"v({name})"] for name in ("bus", "out"))
    if t[0] > -0.01 or t[-1] < 10 or not np.isfinite([t, bus, out]).all():
        raise ValueError(f"Invalid transient at {charge} fC")
    # Average the last microsecond, after the nominal sampling aperture.
    late = np.linspace(9, 10, 101)
    sf_v, buf_v = (float(np.interp(late, t, v).mean()) for v in (bus, out))
    transfer.append(dict(charge_fc=charge, sf_out_v=round(sf_v, 9), buf_out_v=round(buf_v, 9)))

# The final trace is the largest charge in the ordered sweep.
slew, tau = settling(t, bus, sf_v)
meta = json.loads(record.meta_path.read_text())
params = meta["params"]
family = Path.cwd()
doc = dict(version=4, technology=family.parent.name, family=family.name,
           simulator=meta["simulator"], check=meta["check"], view="parax", corner=meta["corner"],
           vdd_v=params["vdd"], temperature_c=params["temperature"],
           dwell_us=params["step_s"] * 1e6, sample_us=[9, 10],
           column_pf=1, bus_pf=params["cbus"] * 1e12,
           slew_v_per_us=round(slew, 9), settling_tau_us=round(tau, 9), transfer=transfer)
validate(doc, family)
print(yaml.safe_dump(doc, sort_keys=False, default_flow_style=None, width=100), end="")
