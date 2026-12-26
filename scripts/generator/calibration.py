"""Offline family calibration contract and simulation-only SV templates."""
import hashlib
import math
from pathlib import Path
import re

import yaml


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate(doc, family):
    """Validate the shared signal path and optional processor output."""
    try:
        if (doc["version"] != 3 or doc["technology"] != family.parent.name
                or doc["family"] != family.name):
            raise ValueError("Wrong calibration version, technology or family")
        q = doc["charge_fc"]
        if (not isinstance(q, list) or not all(map(finite, q)) or q != sorted(set(q))
                or not q or q[0] != 0 or not finite(doc["vdd_v"])):
            raise ValueError("Invalid charge range or supply")
        if not doc["check"] or not re.fullmatch("[0-9a-f]{64}", doc["inputs_sha256"]):
            raise ValueError("Invalid calibration provenance")
        for key, charges in (("sf_out", {1, 25, 40}), ("buf_out", {0, 1, 25, 40})):
            if key == "buf_out" and key not in doc:
                continue
            section = doc[key]
            p, anchors, errors = (section[k] for k in ("parameters", "anchors_v", "residuals_mv"))
            if not all(finite(v) for group in (p, anchors, errors) for v in group.values()):
                raise ValueError("Nonfinite RNM data")
            if set(anchors) != charges or not charges.issubset(q):
                raise ValueError(f"Invalid {key} testbench anchors")
            if errors["aperture_max"] < 0:
                raise ValueError("Invalid aperture residual")
            if key == "sf_out":
                if (min(p["settling_tau_us"], p["slew_v_per_us"], p["drop_v_per_fc"]) <= 0
                        or p["drop_v_per_fc"] <= 2*q[-1]*p["curvature_v_per_fc2"]
                        or not 0 < p["dark_v"] < doc["vdd_v"]
                        or errors["differential_step_rms"] < 0):
                    raise ValueError("Invalid follower transfer or dynamics")
            elif (p["differential_gain_v_per_v"] <= 0 or not finite(p["output_offset_v"])
                  or not 0 < p["dummy_reference_v"] < p["upper_clip_v"] <= doc["vdd_v"]):
                raise ValueError("Invalid buffer transfer")
    except (TypeError, AttributeError, KeyError, ValueError) as exc:
        raise ValueError(f"Invalid {family}/rnm.yaml: {exc}") from exc


def render_rnm(c, *outputs):
    path = c.family_dir / "rnm.yaml"
    if not path.exists():
        return
    payload = path.read_bytes()
    doc = yaml.safe_load(payload)
    validate(doc, c.family_dir)
    values = dict(NAME=c.name, ROWS=c.rows, COLS=c.columns, OUTPUTS=c.outputs,
                  max_fc=float(doc["charge_fc"][-1]))
    for key in outputs:
        if key not in doc:
            return
        values.update(doc[key]["parameters"])
        values.update({f"{key}_{q}": v for q, v in doc[key]["anchors_v"].items()})
    header = (f"// rnm.yaml SHA256 {hashlib.sha256(payload).hexdigest()}\n"
              f"// Calibration inputs SHA256 {doc['inputs_sha256']}\n")
    templates = Path(__file__).with_name("rnm")
    core = (templates / "pixel_array_core.sv.in").read_text()
    for tail, suffix in (("", "rnm.sv"), ("_tb", "rnm_tb.sv")):
        template = (templates / f"{c.topology}{tail}.sv.in").read_text()
        source = re.sub(r"@(\w+)@", lambda m: str(values[m[1]]), template.replace("@PIXEL_ARRAY_CORE@", core))
        yield f"rnm/{c.name}.{suffix}", header + source
