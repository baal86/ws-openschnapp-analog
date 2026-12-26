"""Fit both outputs from the RNM project's extracted scan. Run from the family."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from averif.labels import get_label
from averif.sim.raw import read_raw
from averif.store.runs import RunStore
from generator.calibration import validate
from generator.fit import fit
from stimulus import CHARGE_FC


def section(result, measured, anchors):
    result["anchors_v"] = {q: measured[CHARGE_FC.index(q)] for q in anchors}
    return {group: {k: float(f"{v:.10g}") for k, v in values.items()}
            for group, values in result.items()}


root = Path("sim/rnm/store").resolve()
store = RunStore(root)
rows = pd.read_parquet(get_label(root, "parax") / "results.parquet").sort_values("cond.charge_fc")
if rows["cond.charge_fc"].tolist() != CHARGE_FC or not rows.status.eq("ok").all():
    raise ValueError("Incomplete RNM transfer sweep")

aperture = np.linspace(7.5, 8.25, 751)
time_us = np.linspace(0, 4, 201)
samples = []
for sims, output in zip(rows.sims, rows.value):
    record = store.lookup(sims[0])
    raw = read_raw(record.raw_dir / "scan.raw")
    t = raw["x"] * 1e6 - 50  # relative to the dark-to-active row transition
    bus, ref = (raw["signals"][f"v({name})"] for name in ("bus", "ref"))
    if t[0] > 0 or t[-1] < aperture[-1]:
        raise ValueError("Incomplete row transient")
    means = [np.interp(aperture, t, v).mean() for v in (bus, ref)]
    samples.append([*means, output, *np.interp(time_us, t, bus)])

data = np.array(samples).T
if not np.isfinite(data).all():
    raise ValueError("Nonfinite RNM measurements")
sf, buf = fit(data, CHARGE_FC, time_us, linear_max_fc=25)
# Charge is the only swept parameter.
meta = json.loads(record.meta_path.read_text())
params = meta["params"]
family = Path.cwd()
doc = dict(version=3, technology=family.parent.name, family=family.name,
           simulator=meta["simulator"], check=meta["check"], view="parax", corner=meta["corner"],
           vdd_v=params["vdd"], temperature_c=params["temperature"],
           dwell_us=params["step_s"] * 1e6, aperture_us=[7.5, 8.25],
           column_pf=1, bus_pf=params["cbus"] * 1e12, charge_fc=CHARGE_FC,
           sf_out=section(sf, data[0], [1, 25, 40]),
           buf_out=section(buf, data[2], [0, 1, 25, 40]))
validate(doc, family)
print(yaml.safe_dump(doc, sort_keys=False), end="")
