"""Publish the six saved Averif measurements in RNM units."""
from pathlib import Path

import pandas as pd
import yaml
from averif.labels import get_label
from generator.calibration import validate
from spec import CHARGE_FC


run = get_label(Path("sim/rnm/store").resolve(), "parax")
card = yaml.safe_load((run / "scorecard.yaml").read_text())
params = card["design"]["parameters"]
results = pd.read_parquet(run / "results.parquet").sort_values("cond.charge_fc")
if not results.status.eq("ok").all():
    raise ValueError("Incomplete RNM measurements")


def output(signal):
    prefix = "RNM_" + signal.upper()
    rows = results[results.check == prefix + "_TRANSFER"]
    if rows["cond.charge_fc"].tolist() != CHARGE_FC:
        raise ValueError(f"Incomplete {signal} transfer")
    slew = results.loc[results.check == prefix + "_SLEW", "value"].item()
    tau = results.loc[results.check == prefix + "_TAU", "value"].item()
    return dict(slew_v_per_us=round(slew / 1e6, 9), settling_tau_us=round(tau * 1e6, 9),
                transfer_v=rows.value.round(9).tolist())


family = Path.cwd()
doc = dict(version=5, technology=family.parent.name, family=family.name,
           simulator=card["provenance"]["engine"], view=card["design"]["name"],
           corner=results["cond.corner"].unique().item(),
           vdd_v=params["vdd"], temperature_c=params["temperature"],
           dwell_us=params["step_s"] * 1e6, sample_us=[9, 10],
           column_pf=1, sf_out_pf=params["cbus"] * 1e12,
           charge_fc=CHARGE_FC, sf_out=output("sf_out"), buf_out=output("buf_out"))
validate(doc, family)
print(yaml.safe_dump(doc, sort_keys=False, default_flow_style=None, width=100), end="")
