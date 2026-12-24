# ND2PS pixel verification

From this family directory (two levels above this README), run
`make verify DUT=ip_pixel_nd2ps VIEW=schematic` or use `VIEW=both`.
Both views use the schematic ip_current_source. The Magic label siminj
names the existing M1 diode contact connection without adding a port.
Check that extraction retains this name before interpreting parax results.
The custom diode omits a 7 × 3 µm corner from the 13.5 µm square.
Simulation and LVS export use 161.25 µm² with the original 54 µm perimeter
for both the pixel and the pixel nested inside the dummy.

## Stimulus and provisional acceptance limits

* DC sweeps the diode with reset off and the row selected. At 1.5, 2.0
  and 2.3 V, DC_BIAS requires 0.9–1.1 µA. SF_GAIN reports dVcol/dVPD
  in V/V using centered differences on the 10 mV grid. The sweep starts
  at 1.45 V to keep the 1.5 V sample and its neighbors clear of the
  extracted sweep’s first-point startup artifact. SF_OFFSET reports VPD − Vcol, including
  the row switch and mirror loading. Both are informative. GAIN remains
  the separate transient charge response.
* At 2.3 V both follower measurements share the MODELS and PVT sweeps
  and 50 paired statistical draws at 3.3 V and 27 °C (seed 42). Each
  draw combines global process and local mismatch in the pixel and
  schematic bias circuit. The reported standard deviations describe
  loaded path spread. They do not estimate temporal noise or guarantee
  worst-case bounds.
* Start both diodes at 1.2 V with the rows off. Assert reset from 1 to
  21 µs. A soft reset continues to creep. Report the first time after
  the last excursion outside ±25 mV of the 20–21 µs mean, measured
  from assertion. The 10 µs budget depends on this finite reference.
* Select twice, starting at 22 and 1022 µs. Measure column settling
  from the start of each edge to sustained ±1 mV of its final 1 µs
  average. Require a rise of at least 200 mV and the full aperture
  in tolerance. The row is disconnected between reads.
* Remove 1 fC (6241.51 electrons) from siminj between reads. GAIN is
  (reference − signal) on the illuminated column minus the same
  difference on a dark twin. The 1–100 mV and 1–1000 µV RMS noise
  limits are broad sanity checks. Compare results at the same load.

## Read noise

CDS integrates the one-sided column PSD with weight
4 sin²(π f × 1 ms) sinc²(f × 1 µs), using normalized sinc.
Interpolate the 1 Hz–1 GHz spectrum to 50 Hz spacing through 20 MHz.
The zero-frequency weight vanishes. The upper cutoff neglects the
remaining aperture-filtered tail. For flat ASD of 1 nV/√Hz the expected
result is approximately 1 µV RMS.

This estimates a single pixel's stationary selected-row read noise at
2.3 V with an ideal diode voltage clamp. It includes the column sink.
It assumes continuous stationary noise across the two reads. It excludes
switching transients, residual reset noise, integrated dark and photon
shot noise, downstream electronics and any extra dark-channel subtraction.
The dark twin is only for response calibration. Estimate equivalent
electrons RMS as 6241.51 × CDS / GAIN with both values in volts.
