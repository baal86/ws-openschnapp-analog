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
mirror B. Both topologies use the same full-sensor `sf_out` fit. In the
nominal extracted `RNM_RAW` sweep the shared curve gave 0.039 mV maximum
aperture error (previously 0.040 mV). Differential step RMS over 0–4 µs
rose from 1.59 to 1.80 mV, with peak error rising from 5.91 to 6.95 mV.
These figures assume a 10 µs dwell and omit external pad effects.

### Family calibration

Generation reads the selected family's `rnm.yaml` without simulation.
A new family can generate Magic, both Verilog views and Liberty before
calibration. A missing file skips the RNM pair. Every calibration requires
`sf_out`. Without `buf_out`, only the no-buffer topology can emit an RNM.
`test-rnm` requires all outputs for the selected topology. Invalid data, a mismatched
family or stale RNM files cause an error.

```sh
make rnm-calibrate CONFIG=config.example.yaml  # or make rnm-calibrate in the family
make test-rnm CONFIG=config.example.yaml
```

Version 3 stores one section per output. One fresh `rnm`-tagged
`RNM_TRANSFER` scan fits both from the same extracted full sensor path
(GF180MCU D, nominal, 3.3 V, 27 °C). This preserves the bus loading used
by the processor. Normal verification still includes both `RNM_TRANSFER`
and the independent `RNM_RAW` sweep in both views.

Edit `charge_sweep` in the family's `sim/column_switch/spec.py` to change
the charge grid. Calibration checks the results against the Averif plan
and records its axis in `rnm.yaml` as metadata. The project name refers
to the switch, but `tb/scan.cir` exercises the preceding dark pixel,
active pixel, dummy, column switch, current source and signal processor.
It represents one loaded readout channel, not a transient of the full array.

An incomplete or invalid scan leaves the previous YAML intact. The input
SHA256 covers the extracted SPICE, bench, PDK inputs, normalized nominal
deck, check, measurement and fitting sources. Both generated files record
this digest and the YAML digest. They identify the fit used for a build.
Generation does not check the layout for changes.

The buffered bench uses a 1 pF column and reference, 5 pF bus and output, a padding
interval and a dark preceding row. The 0.75 µs aperture starts 7.5 µs into a
10 µs dwell. Zero injected charge sets DARK and the constant dummy REF.
For charge q in fC, `sf_out.parameters` gives the bus target in volts as
`dark_v - drop_v_per_fc*q + curvature_v_per_fc2*q²`.
With R = `dummy_reference_v`, the unclipped `buf_out` voltage is
`R + differential_gain_v_per_v*(R - sf_out) + output_offset_v`.
Gain and offset are fitted through 25 fC using measured REF at each charge.
The model holds R at the zero-charge REF.
The upper clip averages the 35 and 40 fC plateau. Zero is a protective
floor, never measured in this sweep. The slew rate (V/µs) and exponential
tail (µs) fit the first 4 µs of each nonzero step relative to the dark
trace. YAML residuals report maximum absolute static errors and RMS
differential transient error. Each `anchors_v` map gives measured aperture volts keyed by charge in fC.

With the committed calibration, the generated model's peak aperture
errors across all ten charges were 0.041 mV raw and 1.00 mV buffered
(rounded up). At 5 and 4 µs dwell, comparing 0, 1, 25 and 40 fC at the
same 75% phase and 0.75 µs width gave peak buffered errors of 11.71
and 15.28 mV. The fit targets 10 µs and ignores dwell-dependent REF
drift and independent buffer dynamics.

Use this model for addressing, polarity, clipping and readout sequencing.
Charge above 40 fC reuses the endpoint. This is a model boundary, not a
physical full-well estimate. The fit omits array-dependent RC, first-column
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
    calibration.py, fit.py      RNM validation, rendering and numeric fits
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
  bench timing and signal mapping in its `calibrate_rnm.py`.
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
See [coverage and timing](technologies/gf180mcuD/nd2ps_15um/sim/COVERAGE.md)
for fixed corner sweeps, Monte Carlo sampling and readout assumptions.

From the repository root:

```sh
make lvs-netlists                        # all schematic LVS references
make parax                               # all parasitic views
make parax PROJECT_NAME=ip_current_source
make verify                              # same suite as bare make in the family
make verify DUT=current_source VIEW=both
make verify-plan DUT=amplifier VIEW=parax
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

Run `python -m unittest discover -s tests` with PyYAML and Make. Temporary
profiles and layout stubs exercise configuration isolation, grid validation,
topology selection and calibration handling without a PDK.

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
`tests/detectors/`. Each family needs a config for each column topology.
The parax job checks calibration even if verification fails after setup.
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
make -f tests/Makefile calibrate CASE_PATH=technologies/gf180mcuD/nd2ps_15um
make -f tests/Makefile detector CASE_PATH=tests/detectors/buffered.yaml
make -f tests/Makefile detector CASE_PATH=tests/detectors/raw.yaml
```

Verification requires one fresh result set per DUT and view, including
finite informative measurements. Calibration requires both outputs in both files. It compares
the shared check ID and `inputs_sha256` against HEAD, then restores the original.
Simulator versions and fitted floats can differ across toolchains. Review differences before updating a fit with `make rnm-calibrate`.

Detector jobs require RNM, unique LVS, Magic DRC and a complete KLayout
report. Only the exact GF180 metal, poly and COMP density and fill rules
listed in `tests/ci.py` are exempt. Check density again at die level,
including the maximum active coverage rule DCF.1d.
