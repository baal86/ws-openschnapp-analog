"""Fit the ND2PS RNM from a fresh, isolated Averif scan in the family directory."""
import hashlib
import json
import re
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
import yaml
from averif.api import plan
from averif.runner import Engine
from averif.sim.raw import read_raw
from averif.store.runs import RunStore

from generator import fit
from generator.calibration import validate

CHARGES = [0, 1, 5, 10, 15, 20, 25, 30, 35, 40]

PROJECT = Path("sim/column_switch")
Q = np.array(CHARGES)
TIME = np.linspace(0, 4, 201)  # us after the dark-to-active row transition


def fingerprint(record):
    # Hash actual extracted circuits, bench and PDK files independent of checkout path.
    inputs = json.loads(record.inputs_path.read_text())
    hashes = {Path(k).name: v for k, v in inputs.items() if not k.endswith("/nom.cir")}
    for path in (Path(__file__), Path(fit.__file__), PROJECT / "spec.py", PROJECT / "measures.py"):
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    # Generated .lib directives contain the absolute PDK location.
    hashes["nom.cir"] = re.sub(r'"[^"]*/', '"', Path("../models/nom.cir").read_text())
    return hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()


def samples(rows, store):
    check = "RNM_TRANSFER"
    rows = sorted(rows, key=lambda r: r["axes"]["charge_fc"])
    if [r["axes"]["charge_fc"] for r in rows] != Q.tolist():
        raise ValueError(f"Incomplete {check} charge sweep")
    traces, inputs = [], set()
    for q, row in zip(Q, rows):
        if (row["check"] != check or row["status"] != "ok"
                or row["corner"] != "nom" or row["mc"] is not None or len(row["sims"]) != 1):
            raise ValueError(f"Invalid {check} at {q} fC: {row['reason']}")
        record = store.lookup(row["sims"][0])
        meta = json.loads(record.meta_path.read_text())
        p = meta["params"]
        if meta["analysis"] != "scan" or not np.allclose(
                [p["vdd"], p["temperature"], p["cbus"], p["step_s"], p["photo"]],
                [3.3, 27, 5e-12, 10e-6, q*1e-9], atol=0):
            raise ValueError(f"Unexpected scan conditions: {p}")
        inputs.add(fingerprint(record))
        raw = read_raw(record.raw_dir / "scan.raw")
        t = raw["x"] * 1e6 - 50
        names = ("bus", "ref", "out")
        signals = [raw["signals"][f"v({k})"] for k in names]
        if not (t[0] < 0 and t[-1] >= 10 and np.isfinite([t, *signals]).all()
                and np.isfinite(row["value"])):
            raise ValueError(f"Incomplete or nonfinite transient at {q} fC")
        aperture = np.linspace(7.5, 8.25, 751)
        means = [np.interp(aperture, t, v).mean() for v in signals]
        if not np.isclose(means[-1], row["value"], rtol=0, atol=1e-6):
            raise ValueError("Scan aperture does not match Averif")
        traces.append([*means[:-1], row["value"], *np.interp(TIME, t, signals[0])])
    if len(inputs) != 1:
        raise ValueError("Calibration inputs changed during scan")
    return np.array(traces).T, inputs.pop()


def output_section(fit_result, measured_v, anchors):
    fit_result["anchors_v"] = {q: measured_v[CHARGES.index(q)] for q in anchors}
    return {group: {k: float(f"{v:.10g}") for k, v in values.items()}
            for group, values in fit_result.items()}


def main():
    deck = plan("parax", root=PROJECT, tags=["rnm"], corner="nom")
    with TemporaryDirectory(dir=".") as tmp:
        store = RunStore(Path(tmp).resolve() / "store")
        engine = Engine(deck, Path(tmp).resolve() / "run", store=store, simulate=True,
                        engine_name="ngspice", write_outputs=False)
        if engine.execute():
            raise RuntimeError("RNM scan failed")
        version = subprocess.check_output(["ngspice", "--version"], text=True)
        family = Path.cwd()
        data, digest = samples(engine.rows, store)
        sf, buf = fit.fit(data, Q, TIME, linear_max_fc=25)
        doc = dict(version=3, technology=family.parent.name, family=family.name,
                   simulator=next(s for s in version.split() if s.startswith("ngspice-")),
                   check="RNM_TRANSFER", inputs_sha256=digest,
                   view="parax", corner="nom", vdd_v=3.3, temperature_c=27,
                   dwell_us=10, aperture_us=[7.5, 8.25], column_pf=1, bus_pf=5,
                   charge_fc=CHARGES,
                   sf_out=output_section(sf, data[0], [1, 25, 40]),
                   buf_out=output_section(buf, data[2], [0, 1, 25, 40]))
        validate(doc, family)
        path = Path(tmp) / "rnm.yaml"
        path.write_text(yaml.safe_dump(doc, sort_keys=False))
        path.replace("rnm.yaml")


if __name__ == "__main__":
    main()
