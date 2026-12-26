from averif import Spec
from measures import transfer

CHARGE_FC = [i / 4 for i in range(161)]

spec = Spec("RNM extraction: loaded pixel, switch, mirror, dummy and processor")
spec.check(
    id="RNM_TRANSFER",
    text="Buffered output at 10 us dwell for RNM calibration",
    measure=transfer,
    over={"charge_fc": CHARGE_FC},
    informative=True,
)
