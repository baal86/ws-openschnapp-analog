import os

from averif import MonteCarlo, Spec, gt, in_range, lt
from measures import output_impedance, sink_current

spec = Spec("OpenSchnapp current source")

for pin, branch in (("A", "VIA:p"), ("B", "VIB:p")):
    for voltage in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0):
        spec.check(
            id=f"DC_{pin}_{int(voltage * 1000)}mV",
            text=f"Branch {pin} current at {voltage} V",
            measure=sink_current,
            args={"branch": branch, "voltage": voltage},
            limit=in_range("0.9 uA", "1.1 uA"),
        )

spec.check(
    id="AC_Z",
    text="Magnitude of src_a output impedance at 1 kHz",
    measure=output_impedance,
    args={"frequency": 1000.0},
    limit=gt("300 MOhm"),
)

samples = int(os.getenv("MC", "0"))
seed = int(os.getenv("SEED", "42"))

spec.check(
    id="MC_I_A_STD",
    text="Absolute branch A current standard deviation",
    measure=sink_current,
    args={"branch": "VIA:p", "voltage": 1.5},
    corners=["process"],
    mc=MonteCarlo(
        samples=samples,
        stat="std",
        seed=seed,
        variations="mismatch",
    ),
    limit=lt("50 nA"),
)
