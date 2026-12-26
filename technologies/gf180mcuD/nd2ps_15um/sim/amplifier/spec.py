from corners import MODEL_CORNERS, PVT_CORNERS, PVT_OVER

from averif import MonteCarlo, Spec, lib, in_range, gt
from measures import follower_offset, aperture_error, dc_gain, linear_range, step_swing, step_excursion, step_slew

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

for tb, output, biases, resistance, loads, llbw in (
    ("follower", "out", (0.5, 1.0, 1.5, 2.0), 10e3, (0, 5), "20MHz"),
    ("inverter", "load", (0.5, 1.0, 1.5), 100e3, (0, 5), "1.5MHz"),
):
    sweep = {
        "vcm": biases,
        "cload": [pf * 1e-12 for pf in loads],
    }

    spec.check(
        id=f"AC_PM_{tb.upper()}",
        text=f"Loop phase margin ({tb})",
        measure=lib.tian_phase_margin,
        args={"analysis": f"ac_{tb}", "voltage": "fb", "current": "Vinj:p"},
        fixed={"rload": resistance, "ac_sig": 0.0},
        limit=in_range("45deg", "90deg"),
        over=sweep,
    )

    spec.check(
        id=f"AC_BW_{tb.upper()}",
        text=f"Closed-loop -3 dB bandwidth ({tb})",
        measure=lib.bandwidth_3db,
        args={"analysis": f"ac_{tb}", "out": output, "f_ref": 1e3},
        fixed={"rload": resistance, "ac_sig": 1.0, "ac_v": 0.0, "ac_i": 0.0},
        limit=gt(llbw),
        over=sweep,
    )

# Provisional limits: ±5% settled swing, at most 10% excursion.
for tb, target in (("follower", 0.25), ("inverter", 1.0)):
    sweep = {"cload": [pf * 1e-12 for pf in (0, 1, 2, 5)]}
    args = {"analysis": f"tran_{tb}"}
    spec.check(
        id=f"TRAN_SWING_{tb.upper()}",
        text=f"Settled output swing ({tb})",
        measure=step_swing, args=args, over=sweep,
        limit=in_range(f"{0.95*target:g} V", f"{1.05*target:g} V"),
    )
    for result in ("overshoot", "undershoot"):
        spec.check(
            id=f"TRAN_{result.upper()}_{tb.upper()}",
            text=f"{result.capitalize()} / settled swing ({tb})",
            measure=step_excursion, args={**args, "result": result},
            over=sweep, limit=in_range("0 V/V", "0.1 V/V"),
        )
    # The 50 ns stimulus can limit the measured output slope.
    for result in ("rise", "fall"):
        spec.check(
            id=f"TRAN_SLEW_{result.upper()}_{tb.upper()}",
            text=f"10–90% {result} slope magnitude ({tb})",
            measure=step_slew, args={**args, "result": result},
            over=sweep, informative=True,
        )

spec.check(
    id="FOLLOWER_OFFSET", 
    text="Unloaded DC Vout minus Vin",
    measure=follower_offset, 
    over={"bias": [0.5, 1.0, 1.5, 2.0]},
    informative=True
)

spec.check(
    id="FOLLOWER_ERROR", 
    text="Worst absolute tracking error in 100 ns aperture",
    measure=aperture_error,
    over={"cload": [0, 2e-12, 5e-12], "delay_us": [0.1, 0.5, 2.0]},
    informative=True
)

spec.check(
    id="FOLLOWER_NOISE_LOAD", 
    text="Follower RMS, 10 kOhm load, 0.1 Hz to 500 kHz",
    measure=lib.integrated_noise, 
    args={"analysis": "noise_loaded"},
    fixed={"rload": 10000, "ac_sig": 1.0, "ac_v": 0.0, "ac_i": 0.0},
    over={"cload": [0, 5e-12], "vcm": [0.5, 1.0, 1.5, 2.0]},
    informative=True
)

probe = dict(measure=lib.tian_phase_margin,
             args={"analysis": "ac_follower", "voltage": "fb", "current": "Vinj:p"},
             fixed={"vcm": 1.0, "cload": 5e-12, "rload": 10000, "ac_sig": 0.0}
)

spec.check(
    id="MODELS", 
    text="Follower phase margin at 1 V and 5 pF across MOS and passive models",
    corners=MODEL_CORNERS, 
    informative=True, 
    **probe
)

spec.check(
    id="PVT", 
    text="Follower phase margin at 1 V and 5 pF across supply and temperature",
    corners=PVT_CORNERS, 
    over=PVT_OVER, 
    informative=True, 
    **probe
)

spec.check(
    id="MC_OFFSET_STD", 
    text="Follower offset spread at 1 V",
    measure=follower_offset, 
    args={"bias": 1.0}, 
    corners=["statistical"],
    mc=MonteCarlo(samples=50, stat="std", seed=42),
    informative=True
)
