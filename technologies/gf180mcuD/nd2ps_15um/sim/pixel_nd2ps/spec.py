from averif import Spec, in_range
from measures import dc, current, settling, gain, cds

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
