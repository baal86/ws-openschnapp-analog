from averif import Spec
from measures import readout_gain, bus_change

spec = Spec("OpenSchnapp column switch and signal processor")
operating = {"vcm": [1.0, 1.5, 2.0], "cbus": [1e-12, 5e-12]}

spec.check(id="READOUT_GAIN", text="Selected OUT / COL step gain at sample time",
           measure=readout_gain, over={**operating, "delay_us": [0.2, 1.0, 5.0]},
           informative=True)
spec.check(id="BUS_CHANGE", text="Signed bus step over 30 ns",
           measure=bus_change, over={**operating, "edge": ["selected", "release", "off"]},
           informative=True)
