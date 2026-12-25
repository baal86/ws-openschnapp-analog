"""Analog CI checks. Run from the repository root."""
from collections import Counter
from pathlib import Path
from contextlib import contextmanager
import json
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# GF180MCU D density.rb only. Keep spacing, antenna and other rules mandatory.
DENSITY = {"DCF.1a", "DCF.1b", "DCF.1d", "PL.8", "MT.3",
           "M1.4", "M2.4", "M3.4", "M4.4", "M5.4"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def klayout(report, top, log):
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


@contextmanager
def detector_build():
    with tempfile.TemporaryDirectory() as tmp:
        build = Path(tmp)
        try:
            yield build
        finally:
            if reports := os.getenv("CI_REPORT_DIR"):
                for pattern in ("mag/*.lvs.report", "gds/*.lyrdb"):
                    for report in build.glob(pattern):
                        shutil.copy2(report, reports)


def detector(config):
    with detector_build() as build:
        cmd = ["make", f"CONFIG={config}", f"BUILD_DIR={build}"]
        subprocess.run([*cmd, "test-rnm", "lvs"], check=True)
        top = json.loads((build / "manifest.json").read_text())["config"]["name"]
        report = (build / "mag" / f"{top}.lvs.report").read_text()
        require("Final result: Circuits match uniquely." in report, "Missing unique LVS match")
        proc = subprocess.run([*cmd, "drc", "klayout_drc"], stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True)
        log = proc.stdout
        print(log)
        proc.check_returncode()
        require(f"Magic DRC: {top} 0 rule groups" in log.splitlines(), "Magic DRC failed")
        klayout(build / "gds" / f"{top}.lyrdb", top, log)


def measurements(family, view="both"):
    import pandas as pd
    import numpy as np
    projects = list((family / "sim").glob("*/project.toml"))
    require(projects, f"No verification projects in {family}")
    views = ("schematic", "parax") if view == "both" else (view,)
    for project in projects:
        for view in views:
            path, = (project.parent / "store/invocations").glob(f"*_{view}_run/results.parquet")
            rows = pd.read_parquet(path)
            require(len(rows) and (rows.status == "ok").all() and np.isfinite(rows.value).all(),
                    f"Missing or invalid measurements in {path}")
            print(project.parent.name, view, len(rows))


def verify(family):
    view = os.getenv("CI_VIEW", "both")
    require(view in ("schematic", "parax", "both"), f"Invalid view: {view}")
    subprocess.run(["make", "-C", family, "verify", f"VIEW={view}"], check=True)
    measurements(family, view)


def fingerprints(payload, family):
    from scripts.generator.calibration import validate

    doc = yaml.safe_load(payload)
    validate(doc, family)
    result = {}
    for key in ("buffered", "raw"):
        require(key in doc and doc[key].get("check"), f"Missing {key} calibration or check")
        result[key] = (doc[key]["check"], doc[key]["inputs_sha256"])
    return result


def calibrate(family):
    path = family / "rnm.yaml"
    original = path.read_bytes()
    committed = subprocess.check_output(["git", "show", f"HEAD:{path}"])
    expected = fingerprints(committed, family)
    previous = path.stat()
    try:
        subprocess.run(["make", "-C", family, "rnm-calibrate"], check=True)
        # The family fitter atomically replaces the file even for an identical fit.
        require(path.stat().st_ino != previous.st_ino and path.stat().st_size,
                "Calibration was not regenerated")
        actual = fingerprints(path.read_bytes(), family)
        for key, value in expected.items():
            require(actual[key] == value,
                    f"Stale {key} calibration: committed {value}, fresh {actual[key]}")
    finally:
        if not path.exists() or path.read_bytes() != original:
            path.write_bytes(original)


def coverage():
    families = {p.parent for p in Path("technologies").glob("*/*/family.yaml")}
    configs = set()
    for path in Path("tests/detectors").glob("*.yaml"):
        doc = yaml.safe_load(path.read_text())
        configs.add((Path("technologies") / doc["technology"] / doc["family"], doc["topology"]))
    expected = {(f, t) for f in families for t in ("generic-column", "generic-column-nobuffer")}
    require(families and configs == expected, f"Detector matrix mismatch: {configs ^ expected}")


if __name__ == "__main__":
    coverage()
    action, path = sys.argv[1:]
    {"detector": detector, "verify": verify, "calibrate": calibrate}[action](Path(path))
