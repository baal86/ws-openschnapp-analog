from averif import Spec
from stimulus import CHARGE_FC
from measures import transfer

spec = Spec("RNM extraction: loaded pixel, switch, mirror, dummy and processor")
spec.check(
    id="RNM_TRANSFER",
    text="Buffered output at 10 us dwell for RNM calibration",
    measure=transfer,
    over={"charge_fc": CHARGE_FC},
    informative=True,
)
