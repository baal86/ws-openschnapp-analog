# ws-openschnapp-analog
Analog parts for the wafer.space implementation of the openschnapp CMOS image sensor. To be included as submodule in actual chip implementation(s).

## Generating a sensor

Run from the repository root with Python 3.10+ and PyYAML. For GDS/LEF
and physical verification, enter the wafer.space Nix shell (Magic, Netgen,
PDK_ROOT and PDK). Set PDK_ROOT explicitly; Make selects PDK from the technology
profile and rejects a conflicting shell PDK. GNU Make 4.3+ is required for
grouped GDS/LEF targets.

```sh
# Generate the source views without requiring the EDA tools
make generate CONFIG=config.example.yaml

# Generate, export GDS/LEF, run hierarchical LVS and verify all analog DUTs
make CONFIG=config.example.yaml

# Independent output directory, suitable for building multiple configurations
make CONFIG=config.example.yaml BUILD_DIR=build/example
```

All generated macro views now live in `build/` by default:

```text
build/
├── config.resolved.yaml
├── manifest.json
├── mag/ip_pixel_array.mag
├── src/ip_pixel_array.v
├── src/ip_pixel_array.nl.v
├── lib/ip_pixel_array.lib
├── rnm/ip_pixel_array.rnm.sv
├── rnm/ip_pixel_array.rnm_tb.sv
├── gds/ip_pixel_array.gds
└── lef/ip_pixel_array.lef
```

The GDS and LEF appear after `make gds`. The Makefile stages copies of the
selected family's layout cells, primitive cells and Magic tooling into the
output directory. Before LVS, Xschem automatically generates the reference
netlists in the family's `lvs/` directory and the generator stages them into
`build/lvs/`. Pure source-view generation and GDS export do not require Xschem.
Original design files are never modified by the macro compiler.

Set CONFIG to the actual sensor configuration (default: config.yaml).
Set BUILD_DIR to an independent variant directory (default: build).
Even partial generation stamps the directory with the family path, PDK,
topology, name and array settings. Switching configurations or finding
unmarked outputs stops generation. Use a fresh BUILD_DIR or explicitly
clean a dedicated generated-output directory.
To clean the default build, run `make clean`; to clean a variant, run
`make clean BUILD_DIR=build/example`. Cleaning does not require the
configuration and preserves other variant directories.

Individual targets include `mag`, `verilog`, `lib`, `gds`, `lvs`, `drc`,
`magic`, `klayout_drc`, `test-rnm` and `clean`. For generation alone,
`python scripts/generate.py --config config.example.yaml` also works.

For downstream LibreLane integration, use the macro artifact paths under
`build/` (or the selected BUILD_DIR).

## Standalone real-number simulation

With calibration, full array generation writes `rnm/<name>.rnm.sv` and `rnm/<name>.rnm_tb.sv`. Run the
self-check with Verilator 5 and a C++ toolchain (tested with 5.032 and 5.054).

```sh
make test-rnm CONFIG=config.example.yaml
# Or, from the generated rnm directory alone
verilator --binary --timing --top-module tb ip_pixel_array.rnm.sv ip_pixel_array.rnm_tb.sv
./obj_dir/Vtb
```

Instantiate `<name>_rnm` in a simulation harness. It keeps the logical
`row_select`, `col_select` and `col_reset` indexing across layout rotations.
Each channel owns a contiguous group of columns. Drive the controls and
read the unpacked real outputs `sf_out[ch]` and, when present, `buf_out[ch]`
in volts after an ordinary simulation delay. Remove the former `step` and
`valid` connections from existing harnesses. This simulation interface has
no supply pins, electrical loading or bidirectional pad resolution. Keep
the existing black box for synthesis.

1. Start with all column resets high. Asserting a reset clears every pixel
   in that column, including disconnected pixels. Release it before injecting.
2. Use zero-based indices with `dut.inject_fc(row, col, amount)` or
   `dut.expose(row, col, current_na, duration_us)`. Both add charge immediately
   without advancing time. Positive charge lowers the follower voltage.
   For continuous illumination, split exposure into explicit increments.
3. Select one row and one column per active channel. With no selection,
   multiple selections or the selected column in reset, ignore that channel.
   The model substitutes the dark raw voltage and zero buffered voltage.
   Resetting a segment’s second column also resets its dummy, forcing only
   the buffer to zero if another column is selected. The reference is
   constant and ignores column-select feedthrough.

The model advances the previous response to the exact time of each control
or charge change before applying a new target. During settling it refreshes
the real outputs every 5 ns and snaps to the target within 1 µV. A read can
therefore lag by up to 5 ns. No periodic clock runs during long idle periods.
These are simulation approximations, not detector specifications.

The topology-named model and testbench templates in `scripts/generator/rnm/`
share charge storage, selection and settling in `pixel_array_core.sv.in`. Generation inlines it, so the
emitted model needs no additional include files.

### Experimental raw-only readout

Set `topology: generic-column-nobuffer` to omit the dummy and processor.
Only `sf_out` remains. Top filler replaces those cells and mirror B is
unloaded. The selected column's reset controls validity independently of
other columns. Use a separate build directory when comparing topologies.

The extracted raw bench uses a 1 pF column, a 5 pF bus and no load on
mirror B. Both topologies use the same loaded `sf_out` table. The independent
`RNM_RAW` sweep checks the effect of omitting the processor and dummy load.

### Family calibration

Generation reads the selected family's `rnm.yaml` without simulation.
A new family can generate Magic, both Verilog views and Liberty before
calibration. A missing file skips the RNM pair. The `sf_out` section is
required. Without `buf_out`, only the no-buffer topology can emit an RNM.
`test-rnm` requires all outputs for the selected topology. Invalid data, a mismatched
family or stale RNM files cause an error.

```sh
make rnm-calibrate CONFIG=config.example.yaml  # or make rnm-calibrate in the family
make test-rnm CONFIG=config.example.yaml
```

Version 5 stores the `charge_fc` axis once. Each output section contains
`transfer_v` in matching charge order, `slew_v_per_us` and `settling_tau_us`. Only an explicit
`make rnm-calibrate` replaces the file. Verification and CI run the
measurements without updating or comparing the table.

- `sim/column_switch` measures the switch alone with an ideal column driver
  and capacitive load.
- `sim/readout` checks the processor-loaded bus, timing, dark subtraction,
  and the independent unbuffered `RNM_RAW` sweep.
- `sim/rnm` measures transfer, slew magnitude and effective tail time for
  each of `sf_out` and `buf_out`. The six informative checks share 161 scans
  of a dark pixel, illuminated pixel, dummy, switch, mirror and processor at
  nominal 3.3 V and 27 °C. The largest charge supplies all four timing results.
  `sim/rnm/export.py` reads only the saved scorecard and numerical results.

The RNM project sweeps 0–40 fC in uniform 0.25 fC increments. Edit
`CHARGE_FC` in `sim/rnm/spec.py` to change this axis. The independent readout
sweep keeps its own charge points. The extracted scan uses a 1 pF column and
reference, a 5 pF bus and output, and a 10 µs dwell. Both transfer checks report
the mean from 59–60 µs, or 9–10 µs into the illuminated row. This
late window reduces the contribution of the initial transient. There is
still some drift.

The model interpolates `charge_fc` → target `sf_out.transfer_v`. The **current**
settling bus voltage indexes the same rows in reverse voltage order to
interpolate `buf_out.transfer_v`. Both lookups clamp to the measured endpoints.
The measured transfer includes the clipping knee. No separate gain,
clipping threshold or buffer time constant is used.

Averif measures the falling `sf_out` and rising `buf_out` transitions from
the value 10 ns before row selection to the late mean. Slew is 20% of
the absolute change divided by the 10–30% crossing interval. Effective
τ = (t95 − t75) / ln(5). The exporter converts V/s and seconds to V/µs and µs.

The RNM slews until the remaining error falls below slew × τ, then settles
exponentially. Both directions use the measured `sf_out` rates. The
`buf_out` timing describes the entire path including the follower and
the clipped full-scale endpoint. It is diagnostic. Applying it after
`sf_out` would count the follower delay twice. Independent buffer
dynamics and dwell-dependent reference drift are omitted.

For the checked-in nominal extraction (ngspice 44.2), the measured `sf_out` slew
is 0.146 V/µs and τ is 0.547 µs. The bus falls strictly across the table.
The buffer flattens around 33.5 fC and varies by a few µV on the plateau.
Only the bus must be monotone for the inverse lookup.

The effective `buf_out` slew is 1.433 V/µs and τ is 0.281 µs. Driving
a separate buffer state with those rates reduced the full-scale RMS
error from 125 to 103 mV but increased it from 90 to 119 mV across all
161 dark-to-signal steps (first 4 µs, sampled every 5 ns). The model
therefore keeps the voltage mapping.

Peak absolute errors against the loaded SPICE bench, averaging 0.75 µs
from 75% of each dwell in a standalone Verilator comparison:

| Dwell | Dark → signal samples | SF (mV) | Buffer (mV) |
| --- | --- | ---: | ---: |
| 10 µs | 161 table charges | 0.261 | 1.305 |
| 10 µs | 13 held-out midpoints including the knee | 0.260 | 2.068 |
| 5 µs | 0, 1, 25, 40 fC | 2.477 | 11.722 |
| 4 µs | 0, 1, 25, 40 fC | 2.933 | 13.436 |

At 10 µs, two reverse steps (20.125 and 39.875 fC to dark) gave peak
errors of 0.278 mV SF and 0.133 mV buffered. The independent ten-point
unbuffered scan gave 0.259 mV peak SF error. These are sampled comparisons,
not bounds on all transitions or process corners.

Use this model for addressing, polarity, clipping and readout sequencing.
Charge above 40 fC reuses the endpoint. This is a model boundary, not a
physical full-well estimate. The model omits array-dependent RC, first-column
differences, reset drift, noise, mismatch, PVT, dark current and optical
conversion. The extracted processor also has an unresolved REF wire
resistance warning. Use analog verification for circuit decisions.

## Configuration

```yaml
name: ip_pixel_array
technology: gf180mcuD
family: nd2ps_15um
topology: generic-column
array:
  rows: 16
  columns: 48
  outputs: 2
layout:
  rotation: 90
  row_select_side: right
```

`topology` selects the array placement, internal wiring and simulation model.
Choose `generic-column` (the default) or `generic-column-nobuffer`. Both `config.resolved.yaml` and the manifest record the
selection. The `family` supplies the physical cells. Leaf commands need no
topology.

**columns is the total number of imaging columns**, not columns per output.
It must be divisible by outputs. Rotation is the counterclockwise rotation
of the complete hard macro. `row_select_side` selects `left` or `right`
(default: `right`) in the unrotated coordinate system. Both boundary
frames are always placed, but each row-select port is exposed only on
the selected side. The IP family specifies the pixel pitch and physical
footprints; create another family instead of scaling existing IP.

## Where to make changes

```text
Makefile                        Public targets, selectors and generation
scripts/
  generate.py                   Resolve the requested array or family
  generator/
    config.py, model.py         YAML, units, cells, ports and placements
    topologies/                 Registry, placement and logical wiring
    renderers.py, outputs.py    Magic, Verilog, Liberty, views and manifest
    staging.py                  Build identity and layout/LVS source copies
    calibration.py              RNM table validation and rendering
    rnm/                        SystemVerilog model and testbench templates
  eda/
    targets.mk                  Dispatch selected family, editor and build tools
    family.mk                   Shared netlisting, extraction and Averif targets
    magic/Makefile              GDS/LEF, LVS, Magic and KLayout DRC
    magic/tcl/                   Extraction, export and verification scripts
  verification/report.py        Saved scorecards to HTML, styled by report.css
```

Make passes resolved settings to `scripts/eda/targets.mk` in a temporary include.
Physical checks use copies of the Magic rules in `BUILD_DIR/mag` and
`BUILD_DIR/mag/tcl`. Edit the originals under `scripts/eda/magic`.

### IP library organisation

- `technologies/<technology>/technology.yaml`: Magic technology name, file
  coordinate unit. Optional `pdk`,
  `magic.rcfile`, and `netgen_setup` select PDK installation paths (relative
  to PDK_ROOT or absolute). Defaults match the open_pdks directory convention.
  Optional `klayout.drc` and `klayout.layer_props` specify PDK-relative or
  absolute KLayout assets.
- `technologies/<technology>/technology.mk` supplies the PDK, Xschem startup
  file (`ARRAY_XSCHEMRC`) and SPICE library (`MODEL`) for family and model
  Makefiles. Keep corners and operating points in the technology's `models/`
  directory. Keep extraction dependencies in the family Makefile and
  bench timing and signal mapping in its `sim/rnm/export.py`.
- `technologies/<technology>/<family>/family.yaml`: X/Y pixel
  pitch, supply voltages,
  physical cell footprints, macro access windows, and Liberty integration
  estimates. Optional cell `pins` maps topology pin names to physical
  schematic pin names. Cell geometry and access windows use micrometres;
  each access window specifies its actual Magic layer name.
- `technologies/<technology>/<family>/mag/`: source layout cells and Magic
  startup file. The optional family `layout_dir` selects another source path.
- `technologies/<technology>/<family>/xschem/`: source schematics and symbols. The optional `schematic_dir` selects
  another source path.
- `technologies/<technology>/<family>/lvs/` and `parax/`: generated schematic
  LVS references and extracted parasitic views, respectively; neither is
  tracked in Git.
- `technologies/<technology>/<family>/Makefile`: small family-specific
  settings and LVS transformations. Includes `scripts/eda/family.mk`.
- `technologies/<technology>/models/Makefile`: technology-specific simulation
  model preparation, shared by families using that technology.

### Working on leaf IP

Open a source cell directly in Magic with its family's startup file:

```sh
PROJECT_NAME=ip_sigproc make magic
```

This opens the original layout in the family's source directory, not the
staged copy in build/. With no PROJECT_NAME, make magic generates and
opens the configured array in build/mag/. Manual edits to a generated
array can be overwritten by subsequent generation.

For ordinary leaf cell verification, select the layout cell by name directly
from the repository root (using the same CONFIG and BUILD_DIR as for the macro).
The LVS target generates the family's schematic reference netlists as needed:

```sh
PROJECT_NAME=ip_sigproc make lvs
PROJECT_NAME=ip_sigproc make drc
PROJECT_NAME=ip_sigproc make gds
```

These commands refresh the copies of the family layout without generating the
pixel array. LVS additionally refreshes the generated reference netlists. Reports are written to
`build/mag/` and GDS/LEF to `build/gds/` and `build/lef/`.
Use CONFIG to select the appropriate family, if needed. Alternatively,
select a family directly without a sensor configuration file:

```sh
make magic TECHNOLOGY=gf180mcuD FAMILY=nd2ps_15um PROJECT_NAME=ip_sigproc
make lvs TECHNOLOGY=gf180mcuD FAMILY=nd2ps_15um PROJECT_NAME=ip_sigproc
```

Direct selection requires all three variables, ignores CONFIG, and works
for leaf-cell layout operations, including generate, mag, magic, gds, lvs and
drc. Use a separate BUILD_DIR when switching families, or clean the existing
directory first. With no PROJECT_NAME, the build targets operate on the
configured array macro. For a selected leaf cell, `make generate` and
`make mag` stage the family layout; `make verilog` and `make lib` are supported
only for the array macro.

### Standalone netlist generation and simulation

From `technologies/gf180mcuD/nd2ps_15um`, run `make` or `make verify`.
Both run every configured check on every DUT in schematic and extracted views.
With the PDK, Averif and ngspice available, the only run selectors are
`DUT` and `VIEW` (schematic, parax or both). For example,
`make DUT=column_switch VIEW=parax` runs its complete extracted suite.

From the repository root:

```sh
make lvs-netlists                        # all schematic LVS references
make parax                               # all parasitic views
make parax PROJECT_NAME=ip_current_source
make verify                              # same suite as bare make in the family
make verify DUT=current_source VIEW=both
make verify-view DUT=amplifier VIEW=both  # open one combined offline report
make sim-netlist DUT=current_source VIEW=schematic
make clean-family                        # remove family-generated netlists
```

The report target reads the saved invocation labels without running simulations.
`verify-view` uses Pandoc and the Averif Python environment to write one
self-contained `sim/verification.html` in the family directory. Each successful
render replaces that file. Its index links to each selected DUT and view,
embedded plots and expandable per-point results. Labels can refer to different
runs, so check the invocation and timestamp on each card. Missing or inconsistent
saved artifacts stop the render. The report opens in the default browser
(`open` on macOS, `xdg-open` on Linux). Override
`PANDOC` or `OPEN` to select different executables. Run `make verify` first.

The amplifier AC checks report Tian loop phase margin and closed-loop half-power
bandwidth relative to 1 kHz. The follower drives 10 kΩ directly. The inverter
senses feedback before the two 500 Ω resistors and measures bandwidth at the
100 kΩ termination. Capacitance is applied at the follower output or the
inverter resistor midpoint (0 and 5 pF). Each AC check sweeps bias and load.

Amplifier TRAN checks use 0, 1, 2 and 5 pF of added capacitance. The follower
steps from 1 to 0.75 V and back with a direct load. The −10 inverter steps
from 1 to 0.9 V and back at its input with a 1 V reference. Feedback is
taken before the 1 kΩ resistor and the output is measured after it.

The second cycle uses the median of the final 500 ns of each plateau.
Provisional limits are ±5% around 250 mV or 1 V of settled swing and 10%
of measured swing for each peak excursion beyond the corresponding plateau.
The reported 10–90% rise and fall slope magnitudes include the 50 ns input
edges and load response. They are informative.

These targets use CONFIG if it exists, or default to gf180mcuD/nd2ps_15um
when no config.yaml exists. Select another family with TECHNOLOGY and FAMILY.
They do not require array generation. Alternatively, work locally with
`make -C technologies/gf180mcuD/nd2ps_15um lvs` (schematic netlists only),
`parax`, `verify`, or `clean`. Use `cleanlvs`, `cleanparax`, or `cleansim`
there for individual views. The root `make clean` still cleans only BUILD_DIR.
Regenerate local netlists after a PDK upgrade with `make clean-family`.

PDK_ROOT is required for EDA commands. The top-level build sets PDK from
the selected technology. Direct Magic, Xschem and Netgen sessions require
both PDK_ROOT and PDK in the shell.

For technologies with the KLayout assets defined, `make klayout_drc`
exports GDS and runs that technology's rule deck for the selected project.

The compiler works in integer nanometres and checks exact conversion to
the selected Magic file grid. It preserves Magic hierarchy, and derives
side frames, readout height, top filler count, external ports and overall
macro bounds from the cell footprints. The original cells lack FIXED_BBOX
and have mixed magscale declarations. The family therefore specifies
**nominal abutment footprints and port access windows**, not inferred mask
bounding boxes or auto-scaled child geometry.

For a new pixel pitch or PDK, add an IP family with independently designed
compatible cells and schematics. Rectangular pitches are
supported by the placement model. This does not resize or port the actual
transistors, diodes, or wiring of existing IP. `generic-column` requires one
pixel-width current source and dummy and fixed compatible heights for the
readout strip.
The top filler must tile the remaining segment width exactly.

The family defines effective control-line capacitance per pixel in
`liberty.pixel_capacitance_ff` (femtofarads). The compiler automatically
calculates the load of each input bus bit for the configured array:

- `col_reset` and `col_select`: per-pixel capacitance multiplied by the number of rows.
- `row_select`: per-pixel capacitance multiplied by the total number of columns,
  across all video outputs.

The Liberty writer converts these loads to pF per bit. The initial values
are derived from 0.70 pF per column control line and 1.4 pF per row control
line of the original 256-column, 192-row array. Scaling is always enabled;
the estimates include wiring and peripheral loading only insofar as they
were included in the original estimates and do not separately model fixed
edge loads. They are not extracted or characterised timing data.

## Validation

The original 48-column, 16-row, two-output Magic layout is byte-identical
to the output of d19a7fa. Verilog now follows the common macro port order;
port names, widths and intended connectivity remain unchanged. Use named
port connections rather than the old positional interface. The Liberty
library identifier follows the macro name and voltage_map uses the same
case as the pg_pin voltage_name.

Physical sign-off still requires the wafer.space environment:
```sh
make CONFIG=config.example.yaml BUILD_DIR=build/verification
make klayout_drc CONFIG=config.example.yaml BUILD_DIR=build/verification
make drc CONFIG=config.example.yaml BUILD_DIR=build/verification
```

Do not treat software regression checks as physical sign-off. Check Magic
DRC feedback, macro and GDS LVS reports, and per-cell / abutment DRC for any
new family. PDK upgrades should use a fresh build directory (or clean first).

## Analog CI

Pushes to `main` and all pull requests run separate schematic and parax jobs per family
and one job per detector in
`tests/detectors/`. The YAML files in this directory define the detector matrix.
New runs supersede older runs on the same PR or main ref. Each matrix job
uploads available logs and reports for seven days, even on failure. Family
artifacts include scorecards and plots. Detector artifacts include RNM and
Magic output in `detector.log`, the LVS report and the KLayout marker database.

The workflow uses this repository’s own Nix flake and lockfile. Run `nix develop`
from the repository root to enter the same shell. CI enables the pinned GF180MCU D
PDK with Ciel and requires no parent checkout or private cache.
Run these checks from a clean checkout in that environment:

```sh
make -f tests/Makefile verify CASE_PATH=technologies/gf180mcuD/nd2ps_15um
make -f tests/Makefile detector CASE_PATH=tests/detectors/gf180mcuD_generic-column_nd2ps_15um.yaml
make -f tests/Makefile detector CASE_PATH=tests/detectors/gf180mcuD_generic-column-nobuffer_nd2ps_15um.yaml
```

Verification requires one fresh result set per DUT and view, including
finite informative measurements.

Detector jobs require RNM, unique LVS, Magic DRC and a complete KLayout
report. Only the exact GF180 metal, poly and COMP density and fill rules
listed in `tests/ci.py` are exempt. Check density again at die level,
including the maximum active coverage rule DCF.1d.
