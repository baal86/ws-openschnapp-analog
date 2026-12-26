"""Run with python -m unittest discover -s tests. No installed PDK required."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT / "technologies/gf180mcuD/nd2ps_15um"


class Generation(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = yaml.safe_load((ROOT / "config.example.yaml").read_text())
        self.config.update(name="sensor", technology="alpha", family="short")

    def family(self, tech="alpha", name="short", pitch=15, grid=0.05):
        folder = self.root / tech / name
        mag = folder / "mag"
        mag.mkdir(parents=True)
        (mag / ".magicrc").touch()
        profile = dict(magic=dict(name="grid_" + tech, unit_um=grid, rcfile=tech + "/magic.rc"),
                       pdk="pdk_" + tech, netgen_setup=tech + "/setup.tcl")
        (folder.parent / "technology.yaml").write_text(yaml.safe_dump(profile))
        (folder.parent / "technology.mk").write_text(
            f"ARRAY_XSCHEMRC := $(PDK_ROOT)/{tech}/init.tcl\nMODEL := $(PDK_ROOT)/{tech}/spice.lib\n")
        (folder / "Makefile").write_text(
            "include ../technology.mk\nsim-netlist:\n"
            "\t@echo $(PDK) $(ARRAY_MAGICRC) $(ARRAY_XSCHEMRC) $(MODEL)\n")
        # Use footprint metadata only. No layout geometry or real schematics.
        data = yaml.safe_load((REAL / "family.yaml").read_text())
        data["pitch_um"][0] = pitch
        for role, cell in data["cells"].items():
            cell["name"] = f"{name}_{role}"
            if cell["size_um"][0] % 15 == 0:
                cell["size_um"][0] = cell["size_um"][0] // 15 * pitch
            (mag / (cell["name"] + ".mag")).write_text(f"magic\ntech grid_{tech}\n")
        data["cells"]["pixel"]["pins"] = {"col": "sense"}
        (folder / "family.yaml").write_text(yaml.safe_dump(data))
        return folder

    def make(self, target="generate", build="build", error=None, *args):
        config = self.root / "config.yaml"
        config.write_text(yaml.safe_dump(self.config))
        env = dict(os.environ, PDK_ROOT=str(self.root))
        env.pop("PDK", None)
        result = subprocess.run(["make", target, f"PYTHON={sys.executable}", f"CONFIG={config}",
                                 f"TECHNOLOGY_ROOT={self.root}", f"BUILD_DIR={self.root/build}", *args],
                                cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stdout)
        else:
            self.assertEqual(result.returncode, 0, result.stdout)
        return result.stdout

    def test_onboarding(self):
        a = self.family()
        self.family(name="wide", pitch=16)
        self.make("test-rnm", error="Missing RNM")
        build = self.root / "build"
        self.assertEqual(len(json.loads((build / "manifest.json").read_text())["files"]), 4)
        self.assertIn(".sense(col[0])", (build / "src/sensor.nl.v").read_text())
        doc = yaml.safe_load((REAL / "rnm.yaml").read_text())
        doc.update(technology="alpha", family="short")
        path = a / "rnm.yaml"
        path.write_text(yaml.safe_dump(doc))
        self.make()
        self.assertIn("buf_out", (build / "rnm/sensor.rnm.sv").read_text())
        self.config["topology"] = "generic-column-nobuffer"
        self.make(build="raw")
        self.assertNotIn("buf_out", (self.root / "raw/rnm/sensor.rnm.sv").read_text())
        del doc["buf_out"]
        path.write_text(yaml.safe_dump(doc))
        self.make(build="raw")
        self.assertIn("sf_out", (self.root / "raw/rnm/sensor.rnm.sv").read_text())
        self.config["topology"] = "generic-column"
        self.make(error="Stale RNM")
        self.make("test-rnm", "missing", "Missing RNM")
        doc["sf_out"]["parameters"]["settling_tau_us"] = float("nan")
        path.write_text(yaml.safe_dump(doc))
        self.make(error="Invalid", build="bad")
        self.config.update(topology="generic-column", family="wide")
        self.make(build="wide")
        self.assertFalse((self.root / "wide/rnm").exists())
        self.assertIn("wide_pixel", (self.root / "wide/mag/sensor.mag").read_text())
        self.assertEqual(json.loads((self.root / "wide/manifest.json").read_text())["pitch_nm"], [16000, 15000])
        (self.root / "alpha/wide/rnm.yaml").write_bytes(path.read_bytes())
        self.make(build="wide", error="Wrong calibration")

    def test_profiles_and_partial_builds(self):
        self.family()
        self.family(name="wide", pitch=16)
        self.family(tech="beta", grid=0.1)
        self.make("verilog")
        original = self.config.copy()
        for key, value in dict(family="wide", name="other", technology="beta",
                               topology="generic-column-nobuffer").items():
            self.config = {**original, key: value}
            self.make("mag", error="fresh BUILD_DIR")
        for tech, unit in (("alpha", 50), ("beta", 100)):
            self.config = {**original, "technology": tech}
            self.make(build=tech + "_build")
            manifest = json.loads((self.root / (tech + "_build/manifest.json")).read_text())
            self.assertEqual(manifest["magic_unit_nm"], unit)
            self.assertEqual(manifest["config"]["technology"], tech)
            log = self.make("sim-netlist")
            self.assertIn(f"pdk_{tech} {self.root}/{tech}/magic.rc {self.root}/{tech}/init.tcl "
                          f"{self.root}/{tech}/spice.lib", log)
        self.family(tech="offgrid", grid=0.3)
        self.config["technology"] = "offgrid"
        self.make(error="off the")
