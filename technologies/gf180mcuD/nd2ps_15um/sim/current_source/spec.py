from averif import Spec, gt
from measures import output_impedance, sink_current

spec = Spec("OpenSchnapp current source")

for pin, branch in (("A", "VIA:p"), ("B", "VIB:p")):
    spec.check(
        id=f"DC_{pin}",
        text=f"src_{pin.lower()} sinks current with both outputs at 1.5 V",
        measure=sink_current,
        args={"branch": branch, "voltage": 1.5},
        limit=gt("0 A"),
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
