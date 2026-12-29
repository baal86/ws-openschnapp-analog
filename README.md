# OpenSchnapp analog

This repository contains the analog cells and pixel-array generator for the
OpenSchnapp CMOS image sensor. Use the [root Makefile](Makefile) to build a
detector macro for chip integration. Use the [family Makefile](technologies/gf180mcuD/nd2ps_15um/Makefile)
to work on individual cells and run analog verification.

## Build the example detector

Start at the repository root. The [Nix shell](flake.nix) provides the tools.
For physical builds and circuit simulation, enable the GF180MCU D primitives
under the shell's `PDK_ROOT`. The following revision matches the
[CI setup](.github/actions/setup_nix/action.yaml).

```sh
nix develop
export PDK=gf180mcuD
ciel enable 2fdf40d5736413bb321c31418462aefc17b919b8 --pdk-root "$PDK_ROOT" --pdk "$PDK" --include-libraries gf180mcu_fd_pr
```

The [example](config.example.yaml) uses the `nd2ps_15um` family with 16 rows,
48 active columns and two video outputs. Each output serves 24 columns.
Copy it to the default configuration name once, or pass
`CONFIG=config.example.yaml` to each root Make command.

```sh
cp -n config.example.yaml config.yaml
make generate
make
make magic_drc klayout_drc
make test_rnm
```

| Target | Result |
| --- | --- |
| `generate` | Stages the layout cells and configuration, then writes the macro views under `build/`. Requires GNU Make 4.3+, yq (Go), Python and PyYAML. |
| `gds` | Exports GDS and LEF with Magic into `build/gds/` and `build/lef/`. |
| `lvs` | Extracts the layout and runs Netgen. See `build/mag/lvs.report`. |
| `magic_drc`, `klayout_drc` | Check the layout. See `build/mag/drc.log` and `build/gds/<name>.lyrdb`. |
| `test_rnm` | Compiles and runs the generated SystemVerilog testbench with Verilator. |

Bare `make` stages, generates, exports GDS/LEF and runs LVS. Run DRC,
the real-number model (RNM) test and family verification separately.

### Configuration and outputs

Set the macro name, technology, family and array dimensions in the detector
YAML. The column count must divide evenly among outputs. Choose the row-select
side before applying the layout rotation in multiples of 90 degrees.

**Use a clean build when switching detectors or changing cells.** The staging
recipe copies the configuration only when `build/config.yaml` is missing.
Run `make clean` to remove the generated build directory before rebuilding.
The [generator entry point](scripts/generate.py) currently reads
`build/config.yaml`, uses `technologies/` and writes to `build/`. It selects
`generic-column` directly, even for a YAML requesting `generic-column-nobuffer`.
Keep the default paths and use `generic-column` for now.

For the example, the main integration files are the Magic layout
`mag/ip_pixel_array.mag`, Verilog black box `src/ip_pixel_array.v`,
structural netlist `src/ip_pixel_array.nl.v` and Liberty file
`lib/ip_pixel_array.lib`, all relative to `build/`. The default build
uses Netgen's black-box mode. Check leaf cells separately against their
schematics.

### Real-number simulation

Generation uses the family's existing [rnm.yaml](technologies/gf180mcuD/nd2ps_15um/rnm.yaml)
to emit `rnm/ip_pixel_array.rnm.sv` and `rnm/ip_pixel_array.rnm_tb.sv`
under `build/`. **Recalibration is currently unavailable and is planned to
return.** Running the testbench exercises the saved model without updating it.

The model accepts `row_select`, `col_select` and `col_reset`. Use the
hierarchical tasks `inject_fc(row, col, amount)` for charge in fC or
`expose(row, col, current_na, duration_us)` for a constant current.
The nominal table spans 0–40 fC at 3.3 V and 27 °C. The model settles
`sf_out` and maps its instantaneous voltage to `buf_out`. These real-valued
outputs are for behavioral simulation. Use the circuit decks to assess
loading, noise and process variation.

## Verify a family or cell

Run these commands from the [family directory](technologies/gf180mcuD/nd2ps_15um)
with the PDK environment set as above.

```sh
cd technologies/gf180mcuD/nd2ps_15um
make verify
```

Verification discovers the `averif/ip_*/` projects for the amplifier,
column switch, current source, pixel and signal processor. By default it runs
both Xschem schematic netlists and Magic parasitic extractions. Select a
single view with `make verify VIEW=schematic` or `make verify VIEW=parax`.
The separate `averif/rnm/` directory falls outside this selection.

For a single cell, use the cell name for layout operations and the Averif
project path for simulation. For example, from the same directory run

```sh
make magic PROJECT_NAME=ip_sigproc
make lvs PROJECT_NAME=ip_sigproc
make parax PROJECT_NAME=ip_sigproc
make averif/ip_sigproc/parax.simulated
(cd averif/ip_sigproc && averif show parax)
```

`magic` opens the source layout in `mag/`. Leaf LVS compares it with
the schematic in `xschem/` and writes `mag/ip_sigproc.lvs.report`.
Simulation netlists go to `sim/` and `parax/`. Each Averif project contains
its own benches, checks and measurements.

## Continuous integration

[Analog CI](.github/workflows/analog.yml) runs on pull requests and pushes
to `main`. It discovers families by `technologies/*/*/family.yaml` and runs
schematic and parax verification in separate jobs. Each YAML in
[tests/detectors](tests/detectors) gets a job for GDS export, LVS, Magic DRC,
KLayout DRC and the RNM testbench. The two detector filenames describe the
requested topologies, subject to the generator limitation above.

Magic must report zero rule groups. KLayout excludes only the rule IDs in
`klayout.allowed_rules` in the [technology profile](technologies/gf180mcuD/technology.yaml).
Check the job summaries and the available diagnostic logs, retained for seven days.
