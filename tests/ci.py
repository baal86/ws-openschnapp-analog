"""Analog CI checks. Run from the repository root."""
from collections import Counter
from pathlib import Path
import json
import os
import sys
import xml.etree.ElementTree as ET

import yaml

# GF180MCU D density.rb only. Keep spacing, antenna and other rules mandatory.
DENSITY = {"DCF.1a", "DCF.1b", "DCF.1d", "PL.8", "MT.3",
           "M1.4", "M2.4", "M3.4", "M4.4", "M5.4"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def klayout(build):
    top = json.loads((build / "manifest.json").read_text())["config"]["name"]
    report = build / "gds" / f"{top}.lyrdb"
    log = (build / "klayout.log").read_text()
    root = ET.parse(report).getroot()
    require(root.tag == "report-database" and root.findtext("top-cell") == top
            and root.find("categories/category") is not None and root.find("items") is not None,
            "Incomplete KLayout report or wrong top cell")
    counts = Counter(item.findtext("category", "").strip("'") for item in root.find("items"))
    print("KLayout markers:", dict(counts))
    unexpected = counts.keys() - DENSITY
    require(not unexpected, f"Non-density violations: {sorted(unexpected)}")
    n = sum(counts.values())
    result = f"FAILURE ({n} violation(s))" if n else "SUCCESS (0 violations)"
    require("DRC RESULT: " + result in log and "ERROR:" not in log,
            "KLayout run incomplete or marker count disagrees with report")


def measurements(family, view):
    import pandas as pd
    import numpy as np
    require(view in ("schematic", "parax", "both"), f"Invalid view: {view}")
    projects = list((family / "sim").glob("*/project.toml"))
    require(projects, f"No verification projects in {family}")
    views = ("schematic", "parax") if view == "both" else (view,)
    for project in projects:
        for view in views:
            store = project.parent / "store/invocations"
            paths = list(store.glob(f"*_{view}_run/results.parquet"))
            require(len(paths) == 1, f"Expected one {view} result in {store}, found {len(paths)}")
            path = paths[0]
            rows = pd.read_parquet(path)
            require(len(rows) and (rows.status == "ok").all() and np.isfinite(rows.value).all(),
                    f"Missing or invalid measurements in {path}")
            print(project.parent.name, view, len(rows))


def fingerprint(payload, family):
    from scripts.generator.calibration import validate

    doc = yaml.safe_load(payload)
    validate(doc, family)
    require("buf_out" in doc, "Missing buf_out calibration")
    return doc["check"], doc["inputs_sha256"]


def compare(committed, fresh):
    expected = fingerprint(committed.read_bytes(), fresh.parent)
    actual = fingerprint(fresh.read_bytes(), fresh.parent)
    require(actual == expected, f"Stale calibration: committed {expected}, fresh {actual}")


def coverage():
    families = {p.parent for p in Path("technologies").glob("*/*/family.yaml")}
    configs = set()
    for path in Path("tests/detectors").glob("*.yaml"):
        doc = yaml.safe_load(path.read_text())
        configs.add((Path("technologies") / doc["technology"] / doc["family"], doc["topology"]))
    expected = {(f, t) for f in families for t in ("generic-column", "generic-column-nobuffer")}
    require(families and configs == expected, f"Detector matrix mismatch: {configs ^ expected}")


if __name__ == "__main__":
    action, *args = sys.argv[1:]
    # Preserve the previous local CLI while Make owns the jobs.
    if action in ("verify", "calibrate", "detector"):
        os.environ["CASE_PATH"] = args[0]
        os.execlp("make", "make", "-f", "tests/Makefile", action)
    try:
        if action == "measurements":
            measurements(Path(args[0]), args[1])
        else:
            {"coverage": coverage, "klayout": klayout, "compare": compare}[action](*map(Path, args))
    except (ValueError, OSError, ET.ParseError, yaml.YAMLError) as exc:
        sys.exit(f"{action} failed: {exc}")
