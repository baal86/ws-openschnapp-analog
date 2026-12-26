"""Offline family calibration contract and simulation-only SV templates."""
import hashlib
import math
from pathlib import Path
import re

import yaml


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate(doc, family):
    """Check every section present, including the one not selected for generation."""
    try:
        if (doc["version"] != 2 or doc["technology"] != family.parent.name
                or doc["family"] != family.name):
            raise ValueError("Wrong calibration version, technology or family")
        q = doc["charge_fc"]
        if (not isinstance(q, list) or not all(map(finite, q)) or q != sorted(set(q))
                or not q or q[0] != 0 or not finite(doc["vdd_v"])):
            raise ValueError("Invalid charge range or supply")
        sections = {"buffered", "raw"}.intersection(doc)
        if not sections:
            raise ValueError("No recognized calibration section")
        for key in sections:
            section = doc[key]
            if not re.fullmatch("[0-9a-f]{64}", section["inputs_sha256"]):
                raise ValueError("Invalid calibration input digest")
            p, a, errors = (section[k] for k in ("parameters", "anchors_v", "residuals_mv"))
            if not all(finite(v) for group in (p, a, errors) for v in group.values()):
                raise ValueError("Nonfinite RNM data")
            if (min(p["tau_us"], p["rate_v_us"], p["drop_v_fc"]) <= 0
                    or p["drop_v_fc"] <= 2*q[-1]*p["curve_v_fc2"]
                    or not 0 < p["dark_v"] < doc["vdd_v"]):
                raise ValueError("Invalid follower transfer or dynamics")
            raw = key == "raw"
            anchors = {"raw1", "raw25", "raw40"} if raw else {"raw25", "out0", "out1", "out25", "out40"}
            if set(a) != anchors or not {1, 25, 40}.issubset(q):
                raise ValueError("Missing or unexpected RNM testbench anchors")
            if section["src_b"] != ("open" if raw else "dummy"):
                raise ValueError("Wrong mirror load")
            if not raw and (p["gain"] <= 0 or not 0 < p["ref_v"] < p["clip_v"] <= doc["vdd_v"]):
                raise ValueError("Invalid buffer transfer")
            if min(errors["raw_max"], errors["differential_step_rms"],
                   0 if raw else errors["out_max"]) < 0:
                raise ValueError("Invalid fit residual")
    except (TypeError, AttributeError, KeyError, ValueError) as exc:
        raise ValueError(f"Invalid {family}/rnm.yaml: {exc}") from exc


def render_rnm(c, key):
    path = c.family_dir / "rnm.yaml"
    if not path.exists():
        return
    payload = path.read_bytes()
    doc = yaml.safe_load(payload)
    validate(doc, c.family_dir)
    if key not in doc:
        return
    section = doc[key]
    values = dict(NAME=c.name, ROWS=c.rows, COLS=c.columns, OUTPUTS=c.outputs,
                  max_fc=float(doc["charge_fc"][-1]), **section["parameters"], **section["anchors_v"])
    header = (f"// rnm.yaml SHA256 {hashlib.sha256(payload).hexdigest()}\n"
              f"// Calibration inputs SHA256 {section['inputs_sha256']}\n")
    templates = Path(__file__).with_name("rnm")
    core = (templates / "pixel_array_core.sv.in").read_text()
    for tail, suffix in (("", "rnm.sv"), ("_tb", "rnm_tb.sv")):
        template = (templates / f"{c.topology}{tail}.sv.in").read_text()
        source = re.sub(r"@(\w+)@", lambda m: str(values[m[1]]), template.replace("@PIXEL_ARRAY_CORE@", core))
        yield f"rnm/{c.name}.{suffix}", header + source
