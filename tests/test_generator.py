"""Run with python -m unittest discover -s tests. No installed PDK required."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml


def calibration():
    """Synthetic renderer inputs. No device measurements or PDK required."""
    return dict(
        version=3, technology="alpha", family="short", check="fixture",
        inputs_sha256="0"*64, charge_fc=[0, 1, 25, 40], vdd_v=2,
        sf_out=dict(parameters=dict(dark_v=1, drop_v_per_fc=.01, curvature_v_per_fc2=0,
                                    slew_v_per_us=.2, settling_tau_us=1),
                    anchors_v={1: .99, 25: .75, 40: .6},
                    residuals_mv=dict(aperture_max=0, differential_step_rms=0)),
        buf_out=dict(parameters=dict(dummy_reference_v=1, differential_gain_v_per_v=2,
                                     output_offset_v=0, upper_clip_v=1.7),
                     anchors_v={0: 1, 1: 1.02, 25: 1.5, 40: 1.7},
                     residuals_mv=dict(aperture_max=0)),
    )


class Generation(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = dict(name="sensor", technology="alpha", family="short",
                           topology="generic-column", array=dict(rows=4, columns=12, outputs=2),
                           layout=dict(rotation=90, row_select_side="right"))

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
        # Synthetic abutment geometry. Include all roles and a two-pitch processor.
        def cell(role, width, height, *ports):
            label = f"{name}_{role}"
            (mag / f"{label}.mag").write_text(f"magic\ntech grid_{tech}\n")
            access = {pin: dict(layer="wire", rect_um=[i, 0, i+1, 1])
                      for i, pin in enumerate(ports)}
            return dict(name=label, size_um=[width, height], access=access)

        cells = {
            "pixel": cell("pixel", pitch, 15),
            "bottom": cell("bottom", pitch, 4, "VDD", "VSS", "col_reset", "col_select"),
            "current_source": cell("current_source", pitch, 6, "VDD", "VSS", "sf_out"),
            "sigproc": cell("sigproc", 2*pitch, 6, "buf_out"),
        }
        cells["pixel"]["pins"] = {"col": "sense"}
        for side in ("left", "right"):
            cells[side] = cell(side, 2, 15, "row_select")
            cells["bottom_" + side] = cell("bottom_" + side, 2, 4)
        for role in ("column_switch", "column_switch_first"):
            cells[role] = cell(role, pitch, 2)
        for role in ("dummy", "top"):
            cells[role] = cell(role, pitch, 6)
        caps = dict(col_reset=1, col_select=2, row_select=3)
        data = dict(pitch_um=[pitch, 15], supplies=dict(VDD=2, VSS=0), cells=cells,
                    liberty=dict(pixel_capacitance_ff=caps, max_transition_ns=5))
        (folder / "family.yaml").write_text(yaml.safe_dump(data))
        return folder

    def make(self, target="generate", build="build", error=None, *args):
        config = self.root / "config.yaml"
        config.write_text(yaml.safe_dump(self.config))
        env = dict(os.environ, PDK_ROOT=str(self.root))
        env.pop("PDK", None)
        result = subprocess.run(["make", target, f"PYTHON={sys.executable}", f"CONFIG={config}",
                                 f"TECHNOLOGY_ROOT={self.root}", f"BUILD_DIR={self.root/build}", *args],
                                env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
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
        doc = calibration()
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
