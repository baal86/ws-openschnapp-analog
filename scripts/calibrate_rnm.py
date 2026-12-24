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

from generator.calibration import CHARGES, coefficients

PROJECT = Path("sim/column_switch")
Q = np.array(CHARGES)
TIME = np.linspace(0, 4, 201)  # us after the dark-to-active row transition


def fingerprint(record):
    # Hash actual extracted circuits, bench and PDK files independent of checkout path.
    inputs = json.loads(record.inputs_path.read_text())
    hashes = {Path(k).name: v for k, v in inputs.items() if not k.endswith("/nom.cir")}
    for path in (Path(__file__), PROJECT / "spec.py", PROJECT / "measures.py"):
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    # Generated .lib directives contain the absolute PDK location.
    hashes["nom.cir"] = re.sub(r'"[^"]*/', '"', Path("../models/nom.cir").read_text())
    return hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()


def samples(rows, store):
    rows = sorted(rows, key=lambda r: r["axes"]["charge_fc"])
    if [r["axes"]["charge_fc"] for r in rows] != Q.tolist():
        raise ValueError("Incomplete RNM_TRANSFER charge sweep")
    traces, inputs = [], set()
    for q, row in zip(Q, rows):
        if (row["check"] != "RNM_TRANSFER" or row["status"] != "ok"
                or row["corner"] != "nom" or row["mc"] is not None or len(row["sims"]) != 1):
            raise ValueError(f"Invalid RNM_TRANSFER at {q} fC: {row['reason']}")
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
        bus, ref, out = (raw["signals"][f"v({k})"] for k in ("bus", "ref", "out"))
        if not (t[0] < 0 and t[-1] >= 10 and np.isfinite([t, bus, ref, out]).all()
                and np.isfinite(row["value"])):
            raise ValueError(f"Incomplete or nonfinite transient at {q} fC")
        aperture = np.linspace(7.5, 8.25, 751)
        means = [np.interp(aperture, t, v).mean() for v in (bus, ref, out)]
        if not np.isclose(means[2], row["value"], rtol=0, atol=1e-6):
            raise ValueError("Scan aperture does not match Averif")
        traces.append([*means[:2], row["value"], *np.interp(TIME, t, bus)])
    if len(inputs) != 1:
        raise ValueError("Calibration inputs changed during scan")
    return np.array(traces).T, inputs.pop()


def dynamics(step, measured):
    """Coarse-to-fine least squares for the same slew/one-pole law as settle()."""
    t = TIME[:, None]
    rate, tau = 1., 1.
    for span in (100, 2, 1.1, 1.015):
        factors = np.geomspace(1/span, span, 17)
        best = np.inf
        for r in rate * factors:
            for a in tau * factors:
                linear = np.maximum(0, step/r - a)
                remaining = (step - r*np.minimum(t, linear)) * np.exp(-np.maximum(0, t-linear)/a)
                loss = np.mean((step - remaining - measured)**2)
                if loss < best:
                    best, rate, tau = loss, r, a
    return rate, tau, np.sqrt(best)


def fit(data):
    bus, ref, out = data[:3]
    dark = bus[0]
    gain, curve = np.linalg.lstsq(np.column_stack((Q, -Q**2)), dark-bus, rcond=None)[0]
    raw = dark - gain*Q + curve*Q**2
    # Fit below the knee. Require two high-charge points on a flat plateau.
    linear = Q <= 25
    slope, offset = np.polyfit(ref[linear]-bus[linear], out[linear]-ref[linear], 1)
    clip = out[-2:].mean()
    if not (np.all(np.diff(bus) < 0) and slope > 0 and out[linear].max() < clip
            and abs(out[-1]-out[-2]) < .01 * (clip-out[0])
            and ref[-2]+slope*(ref[-2]-bus[-2])+offset > clip):
        raise ValueError("Expected decreasing bus and resolved upper clipping plateau")
    buffered = np.minimum(clip, ref[0]+slope*(ref[0]-raw)+offset)
    waves = data[3:]
    rate, tau, rms = dynamics(dark-raw[1:], waves[:, :1]-waves[:, 1:])
    return {
        "parameters": dict(dark_v=dark, ref_v=ref[0], drop_v_fc=gain, curve_v_fc2=curve,
                           rate_v_us=rate, tau_us=tau, gain=slope, offset_v=offset, clip_v=clip),
        "residuals_mv": dict(raw_max=1000*max(abs(raw-bus)), out_max=1000*max(abs(buffered-out)),
                             differential_step_rms=1000*rms),
        "anchors_v": dict(raw25=bus[Q == 25][0], out0=out[0], out1=out[1],
                          out25=out[Q == 25][0], out40=out[-1]),
    }


def main():
    deck = plan("parax", root=PROJECT, tags=["rnm"], corner="nom")
    with TemporaryDirectory(dir=".") as tmp:
        store = RunStore(Path(tmp).resolve() / "store")
        engine = Engine(deck, Path(tmp).resolve() / "run", store=store, simulate=True,
                        engine_name="ngspice", write_outputs=False)
        if engine.execute():
            raise RuntimeError("RNM scan failed")
        data, digest = samples(engine.rows, store)
        version = subprocess.check_output(["ngspice", "--version"], text=True)
        doc = dict(version=1, inputs_sha256=digest,
                   simulator=next(s for s in version.split() if s.startswith("ngspice-")),
                   view="parax", corner="nom", vdd_v=3.3, temperature_c=27,
                   dwell_us=10, charge_fc=Q.tolist())
        for group, values in fit(data).items():
            if not np.isfinite(list(values.values())).all():
                raise ValueError(f"Nonfinite {group}")
            doc[group] = {k: float(f"{v:.10g}") for k, v in values.items()}
        coefficients(doc)
        path = Path(tmp) / "rnm.yaml"
        path.write_text(yaml.safe_dump(doc, sort_keys=False))
        path.replace("rnm.yaml")


if __name__ == "__main__":
    main()
