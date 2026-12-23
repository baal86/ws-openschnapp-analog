from averif import Spec, lib, in_range
from measures import dc_gain, linear_range

spec = Spec("OpenSchnapp amplifier")

for tb in ("follower", "inverter"):
    ll = "30uV" if tb == "follower" else "300uV"
    ul = "45uV" if tb == "follower" else "450uV"
    spec.check(
        id=f"NOISE_{tb.upper()}",
        text=f"Integrated output noise ({tb})",
        measure=lib.integrated_noise,
        args={"analysis": f"noise_{tb}"},
        limit=in_range(ll,ul),
        corners=["nom"],
    )

# Provisional gain tolerance for DC verification and linear-range characterization.
gain_tol = 0.01

for tb, nominal_gain, vin_lo, vin_hi in (
    ("follower",   1.0, 1.0, 2.0),
    ("inverter", -10.0, 0.9, 1.0),
):
    analysis = f"dc_{tb}"
    lower, upper = sorted((
        nominal_gain * (1 - gain_tol),
        nominal_gain * (1 + gain_tol),
    ))

    spec.check(
        id=f"DC_GAIN_{tb.upper()}",
        text=f"DC gain between {vin_lo} V and {vin_hi} V ({tb})",
        measure=dc_gain,
        args={"analysis": analysis, "vin_lo": vin_lo, "vin_hi": vin_hi},
        limit=in_range(f"{lower:g} V/V", f"{upper:g} V/V"),
    )

    for result in ("min", "max"):
        spec.check(
            id=f"DC_LINEAR_{result.upper()}_{tb.upper()}",
            text=f"Linear input voltage {result} ({tb}, ±{gain_tol:.0%} gain)",
            measure=linear_range,
            args={
                "analysis": analysis,
                "nominal_gain": nominal_gain,
                "tolerance": gain_tol,
                "anchor": (vin_lo + vin_hi) / 2,
                "result": result,
            },
            informative=True,
        )
