import os

from corners import operating_profile
from averif import Spec
from measures import readout_gain, bus_change, scan_sample, rail_margin

spec = Spec("OpenSchnapp column switch and signal processor")
operating = {"vcm": [1.0, 1.5, 2.0], "cbus": [1e-12, 5e-12]}

spec.check(id="READOUT_GAIN", text="Selected OUT / COL step gain at sample time",
           measure=readout_gain, over={**operating, "delay_us": [0.2, 1.0, 5.0]},
           informative=True)
spec.check(id="BUS_CHANGE", text="Signed bus step over 30 ns",
           measure=bus_change, over={**operating, "edge": ["selected", "release", "off"]},
           informative=True)

spec.check(id="PVT", text="Readout gain 5 us after step at 1 V and 5 pF",
           measure=readout_gain, args={"delay_us": 5.0},
           fixed={"vcm": 1.0, "cbus": 5e-12}, **operating_profile())

dwells = {"target": [10], "speed": [10, 5, 4]}[os.getenv("SCAN", "target")]
scan = {"charge_fc": [0, 1, 25, 40], "dwell_us": dwells}
windows = {**scan, "aperture_us": [0.25, 0.75]}
spec.check(id="SCAN_OUT", text="Mean output from rising strobe",
           measure=scan_sample, args={"result": "out"}, over=windows, informative=True)
spec.check(id="SCAN_ERROR", text="Absolute aperture error vs held row at 9–10 us",
           measure=scan_sample, args={"result": "error"}, over=windows, informative=True)
spec.check(id="SCAN_MARGIN", text="Ideal late output to nearest rail (negative means clipping)",
           measure=rail_margin, over=scan, informative=True)
