from corners import MODEL_CORNERS, PVT_CORNERS, PVT_OVER
from averif import Spec, lib, in_range
from measures import transfer_gain, tracking_offset, sample_error, settled_swing

spec = Spec("OpenSchnapp signal processor")
sweep = {
    "vcm": [0.5, 1.0, 1.5, 2.0],
    "cload": [pf * 1e-12 for pf in (0, 1, 2, 5)],
}

spec.check(
    id=f"NOISE_INPUT",
    text=f"Integrated input RMS noise (0.1 Hz to 500 kHz)",
    measure=lib.integrated_noise,
    args={"analysis": "noise", "spectrum": "inoise_spectrum"},
    over=sweep, 
    limit=in_range("50uV","75uV")
)

spec.check(
    id=f"NOISE_OUTPUT",
    text=f"Integrated output RMS noise (0.1 Hz to 500 kHz)",
    measure=lib.integrated_noise,
    args={"analysis": "noise", "spectrum": "onoise_spectrum"},
    over=sweep, 
    limit=in_range("500uV","750uV")
)

spec.check(
    id="TRAN_SWING",
    text="Settled output change for a -100 mV SIG step",
    measure=settled_swing,
    over=sweep, 
    limit=in_range("0.975V","1.1V")
)

operating = {"vcm": [0.5, 1.0, 1.5, 2.0], "cload": [0, 5e-12]}
spec.check(
    id="TRANSFER", 
    text="SIG, REF and common-mode residual slopes (OUT − REF)",
    measure=transfer_gain, 
    over={**operating, "drive": ["sig", "ref", "both"]},
    informative=True
)

spec.check(
    id="OFFSET", 
    text="Output relative to REF with SIG = REF",
    measure=tracking_offset, 
    over=operating, 
    informative=True
)

spec.check(
    id="SAMPLE_ERROR", 
    text="Absolute mean error vs late SIG plateau, 200 ns aperture",
    measure=sample_error, 
    over={**operating, "delay_us": [0.2, 1.0, 5.0]},
    informative=True
)

probe = dict(measure=transfer_gain,
             args={"drive": "sig"}, fixed={"vcm": 1.0, "cload": 5e-12})
spec.check(
    id="MODELS", 
    text="SIG slope at 1 V and 5 pF across MOS and passive models",
    corners=MODEL_CORNERS, 
    informative=True, 
    **probe
)

spec.check(
    id="PVT", 
    text="SIG slope at 1 V and 5 pF across supply and temperature",
    corners=PVT_CORNERS, 
    over=PVT_OVER, 
    informative=True, 
    **probe
)
