from corners import MODEL_CORNERS, PVT_CORNERS, PVT_OVER
from averif import MonteCarlo, Spec, in_range
from measures import response_error, reset_change, equivalent_noise, current, settling, gain, cds, sf_gain, sf_offset

spec = Spec("OpenSchnapp ND2PS pixel")
loads = {"cload": [1e-12, 5e-12]}

# "voltage" samples the VPD sweep. The design parameter "bias" sets the noise OP.
biases = {"voltage": [1.5, 2.0, 2.3]}
spec.check(id="DC_BIAS", text="Selected column bias current",
           measure=current, over=biases, limit=in_range("0.9uA", "1.1uA"))

statistical = MonteCarlo(samples=50, stat="std", seed=42)
for name, text, measure in (
    ("SF_GAIN", "Selected follower dVcol/dVPD", sf_gain),
    ("SF_OFFSET", "Selected follower VPD minus Vcol", sf_offset),
):
    spec.check(id=name, text=text, measure=measure, over=biases, informative=True)
    spec.check(
        id="MODELS_" + name, 
        text=text + " at 2.3 V across MOS and passive models",
        measure=measure, 
        args={"voltage": 2.3}, 
        corners=MODEL_CORNERS, 
        informative=True
    )

    spec.check(
        id="PVT_" + name, 
        text=text + " at 2.3 V across supply and temperature",
        measure=measure, 
        args={"voltage": 2.3}, 
        corners=PVT_CORNERS, 
        over=PVT_OVER,
        informative=True
    )

    spec.check(
        id="MC_" + name + "_STD", 
        text=text + " statistical spread at 2.3 V",
        measure=measure, 
        args={"voltage": 2.3}, 
        corners=["statistical"],
        mc=statistical, 
        informative=True
    )

for phase in ("reset", "reference", "signal"):
    spec.check(
        id=f"SETTLE_{phase.upper()}", 
        text=f"{phase} settling time",
        measure=settling, 
        args={"phase": phase}, 
        over=loads,
        limit=in_range("1ns", "10us")
    )

spec.check(
    id="GAIN", 
    text="Dark-corrected response per 1 fC",
    measure=gain, 
    over=loads, 
    limit=in_range("1mV", "100mV")
)

spec.check(
    id="CDS", 
    text="Column CDS RMS, 1 us aperture, 1 ms separation",
    measure=cds, 
    over=loads, 
    limit=in_range("1uV", "1mV")
)

spec.check(
    id="LINEARITY", 
    text="Dark-corrected response minus scaled 1 fC response",
    measure=response_error, 
    over={**loads, "charge_fc": [0.25, 0.5, 2.0]},
    informative=True
)

spec.check(
    id="RESET_CHANGE", 
    text="PD change over last reset us or across release",
    measure=reset_change, 
    over={**loads, "interval": ["late", "release"]},
    informative=True
)

spec.check(
    id="CDS_ENC", 
    text="Column read noise in RMS electrons (1 fC calibration)",
    measure=equivalent_noise,
    over={**loads, "aperture_us": [0.5, 1.0, 2.0], "separation_us": [100, 1000]},
    informative=True
)
