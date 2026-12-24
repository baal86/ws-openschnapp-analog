from corners import operating_profile
from averif import Spec, in_range
from measures import response_error, reset_change, equivalent_noise, dc, current, settling, gain, cds

spec = Spec("OpenSchnapp ND2PS pixel")
loads = {"cload": [1e-12, 5e-12]}

for voltage in (1.5, 2.0, 2.3):
    for name, signal, bounds in (
        ("COL", "col", (f"{voltage - 1.3:.2f}V", f"{voltage - 0.4:.2f}V")),
        ("BIAS", "Vsense:p", ("0.9uA", "1.1uA")),
    ):
        spec.check(id=f"DC_{name}_{round(voltage*100)}",
                   text=f"{name} at PD = {voltage} V",
                   measure=dc if name == "COL" else current, args={"signal": signal, "voltage": voltage},
                   limit=in_range(*bounds))

for phase in ("reset", "reference", "signal"):
    spec.check(id=f"SETTLE_{phase.upper()}", text=f"{phase} settling time",
               measure=settling, args={"phase": phase}, over=loads,
               limit=in_range("1ns", "10us"))

spec.check(id="GAIN", text="Dark-corrected response per 1 fC",
           measure=gain, over=loads, limit=in_range("1mV", "100mV"))
spec.check(id="CDS", text="Column CDS RMS, 1 us aperture, 1 ms separation",
           measure=cds, over=loads, limit=in_range("1uV", "1mV"))

spec.check(id="LINEARITY", text="Dark-corrected response minus scaled 1 fC response",
           measure=response_error, over={**loads, "charge_fc": [0.25, 0.5, 2.0]},
           informative=True)
spec.check(id="RESET_CHANGE", text="PD change over last reset us or across release",
           measure=reset_change, over={**loads, "interval": ["late", "release"]},
           informative=True)
spec.check(id="CDS_ENC", text="Column read noise in RMS electrons (1 fC calibration)",
           measure=equivalent_noise,
           over={**loads, "aperture_us": [0.5, 1.0, 2.0], "separation_us": [100, 1000]},
           informative=True)

spec.check(id="PVT", text="Selected column at PD = 2.3 V", measure=dc,
           args={"signal": "col", "voltage": 2.3}, **operating_profile())
