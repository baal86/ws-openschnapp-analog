import os

from averif import MonteCarlo, Spec, gt, in_range, lt
from measures import current_mismatch, output_impedance, sink_current

spec = Spec("OpenSchnapp current source")

for pin, branch in (("A", "VIA:p"), ("B", "VIB:p")):
    spec.check(
        id=f"DC_{pin}",
        text=f"src_{pin.lower()} sinks current with both outputs at 1.5 V",
        measure=sink_current,
        args={"branch": branch, "voltage": 1.5},
        limit=in_range("0.9uA","1.1uA"),
        tags=["smoke", "dc"],
    )

spec.check(
    id="AC_Z",
    text="Magnitude of src_a output impedance at 1 kHz",
    measure=output_impedance,
    args={"frequency": 1000.0},
    informative=True,
    tags=["ac"],
)

samples = int(os.getenv("MC", "0"))
seed = int(os.getenv("SEED", "42"))

spec.check(
    id="MC_I_MATCH",
    text="Standard deviation of signed branch mismatch at 1.5 V",
    measure=current_mismatch,
    corners=["mismatch"],
    mc=MonteCarlo(samples=samples, stat="std", seed=seed, variations="mismatch"),
    informative=True,
    tags=["mc"],
)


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
    tags=["mc", "process"],
)
