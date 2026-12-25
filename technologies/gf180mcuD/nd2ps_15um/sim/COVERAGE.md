# Analog characterization

Run `make` or `make verify` in the family directory. From the repository
root use `make verify` with the usual CONFIG. Only DUT and VIEW narrow the run.
For example, `make DUT=current_source VIEW=schematic` runs the entire
current-source suite on its schematic. Use `make verify-plan` to preview the plan and
`make verify-view` to open saved results.

All new checks are informative. Review individual conditions in each run's
`store/invocations/*/results.parquet`. A summary PASS alone does not establish
that every informative point was evaluated. Inspect status and reason as well
as value. Voltages, currents, capacitances and resistances are in SI units.
Parameters ending in _us or _fc use microseconds or femtocoulombs.

| Project | Result rows per view | Interpretation |
| --- | ---: | --- |
| current_source | 215 | Signed branch imbalance, usable voltage span, rail and temperature dependence, common-drive impedance and branch matching |
| amplifier | 168 | Follower DC tracking, worst absolute error across both edges, loaded RMS noise at the existing phase-margin endpoints |
| sigproc | 125 | Slopes of OUT − REF, baseline offset and finite-aperture settling |
| pixel_nd2ps | 183 | Follower gain, offset and statistical spread, charge residual, late reset drift, release step and equivalent read noise |
| column_switch | 179 | One column driving the same-view signal processor, including release, off-state coupling and a two-row scan with buffered and unbuffered RNM transfer curves |

## Reading the measurements

* COMPLIANCE counts the continuous span ending at 2.5 V inside the existing
  0.9–1.1 µA band, on a 10 mV grid. Zero means no positive span. Subtract a
  positive span from 2.5 V to recover its lower endpoint. ROUT_BIAS drives
  both drains together like AC_Z. It is not an isolated two-port resistance.
* All Monte Carlo checks use the statistical deck at 3.3 V and 27 °C
  with seed 42. MC_I_A_STD measures branch A spread with 100 draws.
  MC_PAIR_STD takes A−B within each of 50 draws at 1.5 V. MC_OFFSET_STD
  measures follower offset at 1 V with 50 draws. The two pixel checks
  share 50 draws at PD = 2.3 V. Each reports sample standard deviation.
  These estimates combine process and local variation. They do not bound
  worst-case behavior. Nominal PAIR_DELTA measures systematic imbalance.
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

Each project includes informative PVT measurements. In table order above these are
branch A at 1.5 V, follower phase margin at 1 V and 5 pF, SIG slope at
1 V and 5 pF, pixel follower gain and offset at PD = 2.3 V and switch-path gain after
5 µs. Each spec uses `MODEL_CORNERS` for individual model changes and
`PVT_CORNERS` with `PVT_OVER` for combined stress. These constants live
in `../../models/corners.py`.
Pixel check IDs append SF_GAIN or SF_OFFSET to the matrix name.

| Check | Models | VDD and temperature | Points per view |
| --- | --- | --- | ---: |
| MODELS | tt, ff, ss, fs, sf, rmin, rmax, cmin, cmax | 3.3 V, 27 °C | 9 |
| PVT | tt, ff, ss | 3.0 and 3.6 V × −20 and 85 °C | 12 |

The first separates MOS, resistance and MIM sensitivities. The second
compares typical and uniform MOS extremes under the same environmental
stress. These are engineering probes without sign-off coverage or new limits.

* **Regression** keeps `nom` (statistical and res_statistical with global
  and mismatch off). **TT** uses typical and res_typical. Keep both so a
  model change cannot silently move existing thresholds.
* MOS letters follow the library NFET/PFET order, including split fs/sf.
  Keep resistors and MIM typical there. Passive corners keep MOS typical.
  rmin/rmax use res_ff/res_ss (800/1200 Ω per square for ppolyf_u_1k).
  cmin/cmax use mimcap_ff/mimcap_ss (0.9/1.1 for 2 fF/µm² MIM).
  Diodes and MOS capacitors stay typical. Extracted wire R and C are fixed.
* The ngspice adapter in Averif e90bd77 only accepts its default
  `variations="mismatch"` setting. The selected GF180 model deck controls
  the actual draws. `statistical.cir` loads statistical MOS and resistor
  sections with both `sw_stat_global=1` and `sw_stat_mismatch=1`. The
  separate process and mismatch aliases remain available for diagnostics.
* Edit `../../models/corners.py` for aliases, model selection and
  voltage/temperature sweeps. Averif e90bd77 needs local corner paths.
  When adding an alias, mirror its file entry in each project.toml.
  `make models` in the family checks those tables and PDK section names.
  For direct Averif use from a DUT directory, first build prerequisites
  with make and export `PYTHONPATH=$(realpath ../../../models)`.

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

The column switch suite runs D = 4 at 0.4, 0.8 and 1 MHz
(10, 5 and 4 µs). At 30 µs column select rises. After padding and a dark row,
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
* DARK_READOUT uses the zero-charge trace at each dwell. pd_step is the
  active PD change between 10 ns means immediately before and after the
  row transition. pd_delta is active PD minus dummy PD over the first
  0.25 µs of strobe. REF, BUS and OUT use that same window. row_change
  subtracts the first dark row after padding from the next dark row.
  This includes selection history and drift across two pixels. Compare views
  to distinguish common drift from differential feedthrough. The dummy
  row stays high, so only the active PD sees the row edge.
* DARK_SUB subtracts a matched zero-charge run from the 1 or 25 fC sample
  at each dwell and aperture. DARK_SUB_ERROR subtracts the corresponding
  late dark-corrected response from that result. Both use signed volts.
  Use the residual to assess signal-dependent settling. A stable offset
  cancels digitally while still consuming headroom before digitization.
  Keep 40 fC in the rail and raw output checks to expose clipping.

Matched dark subtraction models a deterministic difference between two
runs. It does not reproduce noise correlation in repeated reads of one
pixel. The separate pixel CDS check weights stationary noise for two
samples. Neither check simulates a ramp fit. Compare the existing pixel
LINEARITY sweep and the 25 fC response against 25 times the 1 fC response
for charge dependence. The electrical diode and injected charge give
model-dependent conversion and capacitance estimates. They cannot validate
optical collection, quantum efficiency, dark current or physical full well.
