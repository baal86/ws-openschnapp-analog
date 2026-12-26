"""Export paired sf_out and buf_out voltages and the measured sf_out timing."""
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


root = Path("sim/rnm/store").resolve()
store = RunStore(root)
results = pd.read_parquet(get_label(root, "parax") / "results.parquet")
rows = results[results.check == "RNM_BUF_OUT_TRANSFER"].sort_values("cond.charge_fc")
if rows["cond.charge_fc"].tolist() != CHARGE_FC or not results.status.eq("ok").all():
    raise ValueError("Incomplete RNM measurements")

transfer = []
for charge, sims in zip(CHARGE_FC, rows.sims):
    record = store.lookup(sims[0])
    raw = read_raw(record.raw_dir / "scan.raw")
    t = raw["x"] * 1e6 - 50
    sf_out, buf_out = (raw["signals"][f"v({name})"] for name in ("sf_out", "buf_out"))
    if t[0] > -0.01 or t[-1] < 10 or not np.isfinite([t, sf_out, buf_out]).all():
        raise ValueError(f"Invalid transient at {charge} fC")
    # Average the last microsecond, after the nominal sampling aperture.
    late = np.linspace(9, 10, 101)
    sf_v, buf_v = (float(np.interp(late, t, v).mean()) for v in (sf_out, buf_out))
    transfer.append(dict(charge_fc=charge, sf_out_v=round(sf_v, 9), buf_out_v=round(buf_v, 9)))

# Averif reports SI units. The RNM uses microseconds.
slew = results.loc[results.check == "RNM_SF_OUT_SLEW", "value"].item() / 1e6
tau = results.loc[results.check == "RNM_SF_OUT_TAU", "value"].item() * 1e6
meta = json.loads(record.meta_path.read_text())
params = meta["params"]
family = Path.cwd()
doc = dict(version=4, technology=family.parent.name, family=family.name,
           simulator=meta["simulator"], checks=sorted(results.check.unique()), view="parax", corner=meta["corner"],
           vdd_v=params["vdd"], temperature_c=params["temperature"],
           dwell_us=params["step_s"] * 1e6, sample_us=[9, 10],
           column_pf=1, sf_out_pf=params["cbus"] * 1e12,
           slew_v_per_us=round(slew, 9), settling_tau_us=round(tau, 9), transfer=transfer)
validate(doc, family)
print(yaml.safe_dump(doc, sort_keys=False, default_flow_style=None, width=100), end="")
