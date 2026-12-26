from averif import Spec
from measures import slew, tau, transfer

CHARGE_FC = [i / 4 for i in range(161)]
sweep = {"charge_fc": CHARGE_FC}
full_scale = {"charge_fc": [CHARGE_FC[-1]]}

spec = Spec("RNM extraction: loaded pixel, switch, mirror, dummy and processor")
spec.check(id="RNM_SF_OUT_TRANSFER", text="Mean sf_out at 59–60 us",
           measure=transfer, args={"signal": "sf_out"}, over=sweep, informative=True)
spec.check(id="RNM_BUF_OUT_TRANSFER", text="Mean buf_out at 59–60 us",
           measure=transfer, args={"signal": "buf_out"}, over=sweep, informative=True)

spec.check(id="RNM_SF_OUT_SLEW", text="Full-scale sf_out falling slew magnitude, 10–30%",
           measure=slew, args={"signal": "sf_out"}, over=full_scale, informative=True)
spec.check(id="RNM_SF_OUT_TAU", text="Full-scale sf_out tail, (t95 − t75) / ln(5)",
           measure=tau, args={"signal": "sf_out"}, over=full_scale, informative=True)
spec.check(id="RNM_BUF_OUT_SLEW", text="Full-path buf_out rising slew to clipped endpoint, 10–30%",
           measure=slew, args={"signal": "buf_out"}, over=full_scale, informative=True)
spec.check(id="RNM_BUF_OUT_TAU", text="Effective buf_out tail to clipped endpoint, (t95 − t75) / ln(5)",
           measure=tau, args={"signal": "buf_out"}, over=full_scale, informative=True)
