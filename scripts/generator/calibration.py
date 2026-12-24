"""RNM v1 contract shared by the offline generator and the optional fitter."""
import math
import re

CHARGES = [0, 1, 5, 10, 15, 20, 25, 30, 35, 40]


def coefficients(doc):
    if (doc["version"] != 1 or doc["charge_fc"] != CHARGES
            or not re.fullmatch("[0-9a-f]{64}", doc["inputs_sha256"])):
        raise ValueError("Unsupported rnm.yaml calibration or missing input digest")
    p = doc["parameters"]
    if not all(math.isfinite(v) for v in (*p.values(), *doc["anchors_v"].values())):
        raise ValueError("Nonfinite RNM coefficient")
    if (min(p["tau_us"], p["rate_v_us"], p["gain"], p["drop_v_fc"]) <= 0
            or p["drop_v_fc"] <= 2 * CHARGES[-1] * p["curve_v_fc2"]
            or not 0 < p["ref_v"] < p["clip_v"] <= doc["vdd_v"]):
        raise ValueError("Invalid RNM dynamics, transfer or voltage range")
    return {**p, **doc["anchors_v"], "max_fc": float(CHARGES[-1])}
