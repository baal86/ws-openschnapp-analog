"""Render the nominal loaded transfer table into standalone RNM sources."""
import math
from pathlib import Path
import re

import yaml

def render_rnm(c, *outputs):
    def validate(doc, family):
        if (doc["version"] != 5 or doc["technology"] != family.parent.name
                or doc["family"] != family.name):
            raise ValueError("Wrong calibration version, technology or family")
        charges = doc["charge_fc"]
        if (len(charges) < 3 or charges[1] <= 0 or not all(math.isfinite(q) and
                math.isclose(q, i * charges[1]) for i, q in enumerate(charges))):
            raise ValueError("Expected a uniform charge grid starting at zero")
        for name in ("sf_out", "buf_out"):
            if name == "buf_out" and name not in doc:
                continue
            section = doc[name]
            for key in ("slew_v_per_us", "settling_tau_us"):
                if not math.isfinite(section[key]) or section[key] <= 0:
                    raise ValueError(f"Invalid {name} {key}")
            volts = section["transfer_v"]
            if len(volts) != len(charges) or not all(map(math.isfinite, volts)):
                raise ValueError(f"Invalid {name} transfer")
            if name == "sf_out" and any(a <= b for a, b in zip(volts, volts[1:])):
                raise ValueError("Expected strictly decreasing sf_out")

    path = c.family_dir / "rnm.yaml"
    if not path.exists():
        return
    doc = yaml.safe_load(path.read_text())
    try:
        validate(doc, c.family_dir)
    except (KeyError, ValueError, TypeError, AttributeError) as exc:
        raise ValueError(f"Invalid {path}: {exc}") from exc
    # buf_out timing includes sf_out. Applying it again would count that delay twice.
    sf = doc["sf_out"]
    values = dict(NAME=c.name, ROWS=c.rows, COLS=c.columns, OUTPUTS=c.outputs,
                  N=len(doc["charge_fc"]), STEP_FC=doc["charge_fc"][1],
                  slew_v_per_us=sf["slew_v_per_us"], settling_tau_us=sf["settling_tau_us"])
    for output in outputs:
        if output not in doc:
            return
        values[output + "_v"] = ",\n        ".join(map(str, doc[output]["transfer_v"]))

    templates = Path(__file__).with_name("rnm")
    core = (templates / "pixel_array_core.sv.in").read_text()
    for tail, suffix in (("", "rnm.sv"), ("_tb", "rnm_tb.sv")):
        template = (templates / f"{c.topology}{tail}.sv.in").read_text()
        source = re.sub(r"@(\w+)@", lambda m: str(values[m[1]]), template.replace("@PIXEL_ARRAY_CORE@", core))
        yield f"rnm/{c.name}.{suffix}", source
