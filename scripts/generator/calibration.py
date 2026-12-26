"""Render the nominal loaded transfer table into standalone RNM sources."""
import math
from pathlib import Path
import re

import yaml


def validate(doc, family):
    if (doc["version"] != 4 or doc["technology"] != family.parent.name
            or doc["family"] != family.name):
        raise ValueError("Wrong calibration version, technology or family")
    rows = doc["transfer"]
    if len(rows) < 3 or rows[0]["charge_fc"] != 0:
        raise ValueError("Invalid charge range")
    step = rows[1]["charge_fc"]
    for key in ("slew_v_per_us", "settling_tau_us"):
        if not math.isfinite(doc[key]) or doc[key] <= 0:
            raise ValueError(f"Invalid {key}")
    for i, row in enumerate(rows):
        if row.keys() != rows[0].keys() or not all(map(math.isfinite, row.values())):
            raise ValueError("Invalid transfer row")
        if step <= 0 or not math.isclose(row["charge_fc"], i * step):
            raise ValueError("Expected a uniform charge grid")
        if i and row["sf_out_v"] >= rows[i-1]["sf_out_v"]:
            raise ValueError("Expected strictly decreasing sf_out_v")


def render_rnm(c, *outputs):
    path = c.family_dir / "rnm.yaml"
    if not path.exists():
        return
    doc = yaml.safe_load(path.read_text())
    try:
        validate(doc, c.family_dir)
    except (KeyError, ValueError, TypeError, AttributeError) as exc:
        raise ValueError(f"Invalid {path}: {exc}") from exc
    rows = doc["transfer"]
    values = dict(NAME=c.name, ROWS=c.rows, COLS=c.columns, OUTPUTS=c.outputs,
                  N=len(rows), STEP_FC=rows[1]["charge_fc"],
                  slew_v_per_us=doc["slew_v_per_us"], settling_tau_us=doc["settling_tau_us"])
    for output in outputs:
        key = output + "_v"
        if key not in rows[0]:
            return
        values[key] = ",\n        ".join(str(row[key]) for row in rows)

    templates = Path(__file__).with_name("rnm")
    core = (templates / "pixel_array_core.sv.in").read_text()
    for tail, suffix in (("", "rnm.sv"), ("_tb", "rnm_tb.sv")):
        template = (templates / f"{c.topology}{tail}.sv.in").read_text()
        source = re.sub(r"@(\w+)@", lambda m: str(values[m[1]]), template.replace("@PIXEL_ARRAY_CORE@", core))
        yield f"rnm/{c.name}.{suffix}", source
