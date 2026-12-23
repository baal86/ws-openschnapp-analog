import os

from averif import MonteCarlo, Spec, lib, in_range, gt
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

# Separate IDs keep every bias and load visible in the scorecard.
# Capacitance in pF. First case in each group reproduces the Xschem load.
for tb, output, biases, resistance, loads in (
    ("follower", "out", (0.5, 1.0, 1.5, 2.0), 10e3, (0, 5)),
    ("inverter", "load", (0.5, 1.0, 1.5), 100e3, (0, 5)),
):
    if tb=="follower":
        llbw = "20MHz"
    else:
        llbw = "1.5MHz"

    for bias in biases:
        for pf in loads:
            case = f"{tb.upper()}_{round(1000*bias)}MV_{pf}PF"
            label = f"{tb}, Vref={bias:g} V, {resistance/1e3:g} kΩ, {pf} pF"
            params = {"vcm": bias, "rload": resistance, "cload": pf * 1e-12}
            spec.check(
                id=f"AC_PM_{case}",
                text=f"Loop phase margin ({label})",
                measure=lib.tian_phase_margin,
                args={"analysis": f"ac_{tb}", "voltage": "fb", "current": "Vinj:p"},
                fixed={**params, "ac_sig": 0.0},
                limit=in_range("45deg", "90deg"),
            )
            spec.check(
                id=f"AC_BW_{case}",
                text=f"Closed-loop -3 dB bandwidth at {output} ({label})",
                measure=lib.bandwidth_3db,
                args={"analysis": f"ac_{tb}", "out": output, "f_ref": 1e3},
                fixed={**params, "ac_sig": 1.0, "ac_v": 0.0, "ac_i": 0.0},
                limit=gt(llbw),
            )
