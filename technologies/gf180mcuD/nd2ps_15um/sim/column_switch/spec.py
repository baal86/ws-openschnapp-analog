from averif import Spec
from measures import bus_change

spec = Spec("Column switch with a capacitive bus")
spec.check(
    id="BUS_CHANGE",
    text="Signed bus step over 30 ns",
    measure=bus_change,
    over={"vcm": [1.0, 1.5, 2.0], "cbus": [1e-12, 5e-12],
          "edge": ["selected", "release", "off"]},
    informative=True,
)
