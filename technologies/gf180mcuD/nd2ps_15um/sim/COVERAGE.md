# Analog characterization

Run `make verify VIEW=both` from the family directory in the normal GF180MCU
environment. For one sweep add e.g. `DUT=current_source CHECK=PVT`. From the
repository root also supply the usual CONFIG. The existing process check uses
the Makefile default MC=100. MC=0 is rejected by the pinned Averif version
even when filtering that project. No extra Monte Carlo batch is scheduled.

All new checks are informative. Review individual conditions in each run's
`store/invocations/*/results.parquet`. A summary PASS alone does not establish
that every informative point was evaluated. Inspect status and reason as well
as value. Voltages, currents, capacitances and resistances are in SI units.
Parameters ending in _us or _fc use microseconds or femtocoulombs.

| Project | Added conditions per view | Interpretation |
| --- | ---: | --- |
| current_source | 39 | Signed branch imbalance, usable voltage span, rail and temperature dependence, common-drive impedance and paired MOS/resistor corners |
| amplifier | 21 | Follower DC tracking, worst absolute error across both edges, loaded RMS noise at the existing phase-margin endpoints |
| sigproc | 56 | Slopes of OUT − REF, baseline offset and finite-aperture settling |
| pixel_nd2ps | 22 | Charge residual, late reset drift, release step and equivalent read noise |
| column_switch | 36 | One column driving the same-view signal processor, including release and off-state coupling |

## Reading the measurements

* COMPLIANCE counts the continuous span ending at 2.5 V inside the existing
  0.9–1.1 µA band, on a 10 mV grid. Zero means no positive span. Subtract a
  positive span from 2.5 V to recover its lower endpoint. ROUT_BIAS drives
  both drains together like AC_Z. It is not an isolated two-port resistance.
  PVT pairs ff/res_ff or ss/res_ss at the rail and temperature endpoints.
  These are exploratory conditions, not a qualified operating envelope.
* MC_I_A_STD selects process.cir (global on, mismatch off). The ngspice
  adapter accepts the variations string "mismatch" but the included model
  switches determine what varies. Nominal PAIR_DELTA is systematic imbalance.
  A random matching study would need mismatch.cir and paired A−B per seed.
* FOLLOWER_ERROR includes static offset. Each 100 ns aperture begins the
  requested delay after the end of a 50 ns transition. The noise bench
  uses a closed loop with zero feedback injection and a 10 kΩ load.
* TRANSFER uses separate −20 mV SIG and +20 mV REF excursions and a joint
  +20 mV shift. Ideal residual slopes are −10, +10 and zero respectively.
  Raw OUT follows REF under common drive. SAMPLE_ERROR compares a 200 ns
  mean against the late plateau of the same SIG pulse, excluding DC offset.
* LINEARITY subtracts the scaled 1 fC response after dark subtraction.
  The integrated pulse width is 100 µs. Both exports use 161.25 µm²
  and a 54 µm perimeter. Compare within each view. RESET_CHANGE
  uses 10 ns means over the last microsecond of reset and across release.
  CDS_ENC is column spectral noise referred to electrons using that view
  and load's transient gain. Only the CDS filter varies. The calibration
  uses the original 1 ms separation. This excludes photon and reset noise.
* READOUT_GAIN samples a −20 mV column step with a 5 pF output load.
  BUS_CHANGE measures bus voltage from 10 ns before each edge to 10 ns
  after it ends. Off-state change includes drift. The ideal column driver
  isolates the switch and processor from pixel source impedance. This
  bench does not model array fan-out or the first-column layout variant.
