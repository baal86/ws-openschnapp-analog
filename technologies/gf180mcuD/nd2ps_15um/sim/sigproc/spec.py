from averif import Spec, lib, in_range
from measures import settled_swing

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
