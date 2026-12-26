from corners import MODEL_CORNERS, PVT_CORNERS, PVT_OVER

from averif import MonteCarlo, Spec, gt, in_range, lt
from measures import branch_delta, compliance, output_impedance, sink_current

spec = Spec("OpenSchnapp current source")

for pin, branch in (("A", "VIA:p"), ("B", "VIB:p")):
    spec.check(
        id=f"DC_{pin}",
        text=f"Branch {pin} current",
        measure=sink_current,
        over={
            "voltage": [0.5, 1.0, 1.5, 2.0, 2.5, 3.0],
        },
        args={"branch": branch},
        limit=in_range("0.9 uA", "1.1 uA"),
    )

spec.check(
    id="AC_Z",
    text="Magnitude of src_a output impedance at 1 kHz",
    measure=output_impedance,
    args={"frequency": 1000.0},
    limit=gt("300 MOhm"),
)

spec.check(
    id="MC_I_A_STD",
    text="Absolute branch A current standard deviation",
    measure=sink_current,
    args={"branch": "VIA:p", "voltage": 1.5},
    corners=["statistical"],
    mc=MonteCarlo(
        samples=100,
        stat="std",
        seed=42,
    ),
    limit=lt("50 nA"),
)

# The same DC curve supplies all bias points at a given VDD.
biases = [0.25, 0.5, 1.5, 2.5]
rails = [3.0, 3.3, 3.6]
spec.check(
    id="PAIR_DELTA", 
    text="Signed A minus B at equal drain bias",
    measure=branch_delta, 
    over={"voltage": biases, "vdd": rails},
    informative=True
)

spec.check(
    id="COMPLIANCE", 
    text="Contiguous span meeting existing DC band up to 2.5 V",
    measure=compliance, 
    over={"branch": ["VIA:p", "VIB:p"], "vdd": rails},
    informative=True
)

spec.check(
    id="LINE", 
    text="Branch A current versus supply at fixed drain bias",
    measure=sink_current, 
    args={"branch": "VIA:p", "voltage": 1.5},
    over={"vdd": rails, "temperature": [-20, 27, 85]}, 
    informative=True
)

spec.check(
    id="ROUT_BIAS", 
    text="Branch A common-drive |Z| at 1 kHz",
    measure=output_impedance, 
    args={"frequency": 1000.0},
    over={"vmir": biases}, 
    informative=True
)

probe = dict(measure=sink_current,
             args={"branch": "VIA:p", "voltage": 1.5})

spec.check(
    id="MODELS", 
    text="Branch A current at 1.5 V across MOS and passive models",
    corners=MODEL_CORNERS, 
    informative=True, 
    **probe
)

spec.check(
    id="PVT", 
    text="Branch A current at 1.5 V across supply and temperature",
    corners=PVT_CORNERS, 
    over=PVT_OVER, 
    informative=True, 
    **probe
)

spec.check(
    id="MC_PAIR_STD", 
    text="A minus B spread at equal 1.5 V drains",
    measure=branch_delta, 
    args={"voltage": 1.5}, 
    corners=["statistical"],
    mc=MonteCarlo(samples=50, stat="std", seed=42),
    informative=True
)
