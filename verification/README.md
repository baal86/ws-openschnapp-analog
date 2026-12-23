# Schematic verification

Run from the analog repository root with averif, Xschem, ngspice and PDK_ROOT
available. Defaults are gf180mcuD and nd2ps_15um. No array build is required.

```sh
make sim-netlist
make verify-plan
make verify
make verify DUT=amplifier CHECK=N1
make verify DUT=ip_current_source TAG=dc
make verify DUT=current_source CHECK=AC_Z
```

Each project under technologies/gf180mcuD/nd2ps_15um/sim owns its spec,
fixtures and analysis commands. Inspect xschem/simulation/ for DUTs, models/nom.cir for the resolved
model file and each project’s store/latest/scorecard.md for results after a run. The two
projects have separate caches. The nom corner uses the existing statistical
model sections with global variation and mismatch disabled at 27 °C.

* N1 checks positive integrated output noise for an unloaded follower
  at 1 V from 0.1 Hz through 500 kHz.
* DC_A and DC_B share the 0–3.3 V sweep in 10 mV steps. Each checks for
  positive current flowing into its output at 1.5 V.
* AC_Z reports |V/I| at 1 kHz from the 0.01 Hz–100 MHz sweep. The bias
  is 2.5 V on src_a and 3.3 V on src_b. The 1 kHz point is for reporting.

These are smoke checks and characterization only. They do not enforce a
noise budget, current tolerance, compliance range or output impedance limit.

For another measurement on an existing fixture, reuse the analysis in
spec.py. For another electrical configuration, add a fixture in tb/ and
map the analysis name to it in designs/schematic/design.toml. For a new
DUT, register its short name in sim/Makefile and add a sibling project.
ports.txt lists the positional interface used by XDUT. Netlisting fails
if the actual schematic header disagrees. Interactive benches are independent.

The shared models/ directory belongs to the technology. Override MODEL with
the absolute path to sm141064.ngspice if the PDK uses a different location.
Use make -B sim-netlist after changing PDK installations or Xschem settings.
