from corners import MODEL_CORNERS, PVT_CORNERS, PVT_OVER
from averif import Spec
from measures import raw_sample, readout_gain, bus_change, scan_sample, rail_margin, dark_readout, dark_corrected

spec = Spec("OpenSchnapp column switch and signal processor")
operating = {"vcm": [1.0, 1.5, 2.0], "cbus": [1e-12, 5e-12]}

spec.check(
    id="READOUT_GAIN", 
    text="Selected OUT / COL step gain at sample time",
    measure=readout_gain, 
    over={**operating, "delay_us": [0.2, 1.0, 5.0]},
    informative=True
)

spec.check(
    id="BUS_CHANGE", 
    text="Signed bus step over 30 ns",
    measure=bus_change, 
    over={**operating, "edge": ["selected", "release", "off"]},
    informative=True
)

probe = dict(measure=readout_gain, args={"delay_us": 5.0},
             fixed={"vcm": 1.0, "cbus": 5e-12})
spec.check(
    id="MODELS", 
    text="Readout gain 5 us after step at 1 V and 5 pF across MOS and passive models",
    corners=MODEL_CORNERS, 
    informative=True, 
    **probe
)

spec.check(
    id="PVT", 
    text="Readout gain 5 us after step at 1 V and 5 pF across supply and temperature",
    corners=PVT_CORNERS, 
    over=PVT_OVER, 
    informative=True, 
    **probe
)

scan = {"charge_fc": [0, 1, 25, 40], "dwell_us": [10, 5, 4]}
windows = {**scan, "aperture_us": [0.25, 0.75]}
spec.check(
    id="SCAN_OUT", 
    text="Mean output from rising strobe",
    measure=scan_sample, 
    args={"result": "out"}, 
    over=windows, 
    informative=True
)

spec.check(
    id="SCAN_ERROR", 
    text="Absolute aperture error vs held row at 9–10 us",
    measure=scan_sample, 
    args={"result": "error"}, 
    over=windows, 
    informative=True
)

spec.check(
    id="SCAN_MARGIN", 
    text="Ideal late output to nearest rail (negative means clipping)",
    measure=rail_margin, 
    over=scan, 
    informative=True
)

spec.check(
    id="DARK_READOUT", 
    text="Dark row feedthrough and signal at rising strobe",
    measure=dark_readout, 
    over={"dwell_us": scan["dwell_us"],
          "signal": ["pd_step", "pd_delta", "row_change","ref", "bus", "out"]},
    informative=True
)

# Exclude the deliberately saturated 40 fC case from linear readout metrics.
corrected = {**windows, "charge_fc": [1, 25]}
spec.check(
    id="DARK_SUB", 
    text="Signal minus matched dark at strobe",
    measure=dark_corrected, 
    args={"result": "response"}, 
    over=corrected, 
    informative=True
)

spec.check(
    id="DARK_SUB_ERROR", 
    text="Dark-subtracted response minus held-row response",
    measure=dark_corrected, 
    args={"result": "error"}, 
    over=corrected, 
    informative=True
)

# One charge axis for full-path calibration and independent no-buffer verification.
charge_sweep = {"charge_fc": [0, 1, 5, 10, 15, 20, 25, 30, 35, 40]}
spec.check(
    id="RNM_TRANSFER", 
    text="Buffered output at 10 us dwell for RNM calibration",
    measure=scan_sample, 
    args={"result": "out", "dwell_us": 10, "aperture_us": 0.75},
    over=charge_sweep,
    tags=["rnm"], 
    informative=True
)

spec.check(
    id="RNM_RAW", 
    text="Unbuffered SF at 10 us dwell, 5 pF bus, mirror B open",
    measure=raw_sample, 
    over=charge_sweep,
    informative=True
)
