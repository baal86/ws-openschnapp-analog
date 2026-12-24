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
| current_source | 32 | Signed branch imbalance, usable voltage span, rail and temperature dependence, common-drive impedance and TT branch current |
| amplifier | 22 | Follower DC tracking, worst absolute error across both edges, loaded RMS noise at the existing phase-margin endpoints |
| sigproc | 57 | Slopes of OUT − REF, baseline offset and finite-aperture settling |
| pixel_nd2ps | 23 | Charge residual, late reset drift, release step and equivalent read noise |
| column_switch | 57 | One column driving the same-view signal processor, including release, off-state coupling and a two-row scan |

## Reading the measurements

* COMPLIANCE counts the continuous span ending at 2.5 V inside the existing
  0.9–1.1 µA band, on a 10 mV grid. Zero means no positive span. Subtract a
  positive span from 2.5 V to recover its lower endpoint. ROUT_BIAS drives
  both drains together like AC_Z. It is not an isolated two-port resistance.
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

## Corner policy

Every project has one informative PVT probe. In table order above these are
branch A at 1.5 V, follower phase margin at 1 V and 5 pF, SIG slope at
1 V and 5 pF, column voltage at PD = 2.3 V and switch-path gain after
5 µs. The counts above use the default quick profile and target scan.
PROFILE controls **only** these probes. For example, run
`make verify VIEW=both DUT=amplifier CHECK=PVT PROFILE=mos`.
CHECK requires one DUT. Omit both selectors for the full suite.
Use `verify-plan` in place of `verify` to preview. Compare like views.

| PROFILE | GF180 sm141064 sections varied | VDD and temperature | Points per probe per view |
| --- | --- | --- | ---: |
| quick | tt | 3.3 V, 27 °C | 1 |
| mos | tt, ff, ss, fs, sf | 3.3 V, 27 °C | 5 |
| passive | tt, rmin, rmax, cmin, cmax separately | 3.3 V, 27 °C | 5 |
| vt | tt | 3.0 and 3.6 V × −20 and 85 °C | 4 |
| pvt | ff and ss | same four rail/temperature pairs | 8 |

Start with quick. Use mos and passive to isolate sensitivity, vt to
separate environmental effects and pvt for combined stress. These are
engineering probes, without sign-off coverage or new limits. In particular,
PVT no longer assumes that fast MOS always coincides with low resistance.

* **Regression** keeps `nom` (statistical and res_statistical with global
  and mismatch off). **TT** uses typical and res_typical. Keep both so a
  model change cannot silently move existing thresholds.
* MOS letters follow the library NFET/PFET order, including split fs/sf.
  Keep resistors and MIM typical there. Passive profiles keep MOS typical.
  rmin/rmax use res_ff/res_ss (800/1200 Ω per square for ppolyf_u_1k).
  cmin/cmax use mimcap_ff/mimcap_ss (0.9/1.1 for 2 fF/µm² MIM).
  Diodes and MOS capacitors stay typical. Extracted wire R and C are fixed.
* Statistical decks process, mismatch and statistical set global/local
  to 1/0, 0/1 and 1/1 respectively. Keep random draws separate from
  deterministic profiles. Only the existing process MC runs by default.
* Edit `../../models/corners.py` for aliases, profile membership and
  voltage/temperature sweeps. Averif e90bd77 needs local corner paths.
  When adding an alias, mirror its file entry in each project.toml.
  `make models` in the family checks those tables and PDK section names.
  For direct Averif use from a DUT directory, first build prerequisites
  with make and export `PYTHONPATH=$(realpath ../../../models)` and `MC=100`.

## Timed scan

Timing is inferred from [chip revision 964140e](https://github.com/baal86/ws-openschnapp-1x1/tree/964140e71ff6861559edcaac5b8ccfdd9ad6b717/src/cis_ctrl)
and chip_core.sv. No RTL co-simulation. The instantiated controller selects
four columns in parallel, one per channel. Each of 64 column positions
starts with one padding dwell (no row asserted), then 192 active rows.
Busy spans 12,352 dwells. At 10 µs this gives 100 kpixel/s per channel
during active rows, 49,152 pixels in 123.52 ms including padding, or about
398 kpixel/s aggregate before external reset, exposure and idle time.

Dwell selectors 0–3 give D = 1, 4, 16, 64 clocks. For 10 µs those need
0.1, 0.4, 1.6, 6.4 MHz respectively. The pinned implementation uses a
1000 ns clock constraint. Faster clocks than 1 MHz need timing review.
For D > 1 the strobe is high from (D−1)T through the end of the dwell
at DT, measured from row assertion with clock period T. The next row or
column transition coincides with the falling edge. D = 1 gives continuous
high across active rows, without a per-row rising edge.

Allow four clocks for digital reset release. Hold frame start low for at
least two more clocks, set dwell while idle and keep it stable through the
frame. A fresh rising edge takes about 2–3 clocks to start scanning.
Start pulses seen while busy are ignored. Global active-high pixel reset
is separately buffered and asynchronous. Board logic must schedule it.

Run `make verify VIEW=both DUT=column_switch SCAN=speed CHECK=SCAN_OUT,SCAN_ERROR,SCAN_MARGIN`.
The default target uses D = 4 at 0.4 MHz. Speed adds 0.8 and 1 MHz
(5 and 4 µs). At 30 µs column select rises. After padding and a dark row,
the illuminated row starts at 30 µs + two dwells. Sample windows begin
7.5, 3.75 or 3 µs later respectively and last 0.25 or 0.75 µs. These
are assumed ADC apertures, with no pad delay, skew or acquisition model.

* A 20 µs reset precedes 0, 1, 25 or 40 fC injection via siminj. Confirm
  siminj reaches D0 and the follower gate in the extracted pixel.
  The shared mirror sinks the switched bus and a directly connected
  always-selected dummy reference. The dummy uses the same pixel model.
  Assumed loads are 1 pF each on column and REF, 5 pF each on bus and OUT.
  This omits full-array routing, special column geometry and board loading.
* SCAN_OUT is the time-weighted aperture mean. SCAN_ERROR is its absolute
  difference from the 9–10 µs mean on the same row, including drift. The
  bench deliberately holds the row beyond faster dwells for this reference.
  SCAN_MARGIN gives signed distance of late ideal REF + 10(REF − BUS) to
  the nearer rail. Negative means the requested swing is impossible.
  Positive does not guarantee transistor headroom. Check swing and gain
  before interpreting a small error on a saturated waveform.
