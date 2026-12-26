from averif import Spec
from measures import buf_out_transfer, sf_out_slew, sf_out_tau

CHARGE_FC = [i / 4 for i in range(161)]

spec = Spec("RNM extraction: loaded pixel, switch, mirror, dummy and processor")
spec.check(
    id="RNM_BUF_OUT_TRANSFER",
    text="Mean buf_out at 7.5–8.25 us, 10 us dwell",
    measure=buf_out_transfer,
    over={"charge_fc": CHARGE_FC},
    informative=True,
)

full_scale = {"charge_fc": [CHARGE_FC[-1]]}
spec.check(
    id="RNM_SF_OUT_SLEW",
    text="Full-scale falling sf_out slew magnitude, 10–30% of the drop",
    measure=sf_out_slew,
    over=full_scale,
    informative=True,
)
spec.check(
    id="RNM_SF_OUT_TAU",
    text="Full-scale sf_out tail time constant, (t95 − t75) / ln(5)",
    measure=sf_out_tau,
    over=full_scale,
    informative=True,
)
