# ws-openschnapp-analog
Analog parts for the wafer.space implementation of the openschnapp CMOS image sensor. To be included as submodule in actual chip implementation(s).

## Generating a sensor

Run from the repository root with Python 3.10+ and PyYAML. For GDS/LEF
and physical verification, enter the wafer.space Nix shell (Magic, Netgen,
PDK_ROOT and PDK). GNU Make 4.3+ is required for grouped GDS/LEF targets.

```sh
# Generate the four source views without requiring the EDA tools
make generate CONFIG=config.example.yaml

# Generate, export GDS/LEF and run hierarchical LVS
make CONFIG=config.example.yaml

# Independent output directory, suitable for building multiple configurations
make CONFIG=config.example.yaml BUILD_DIR=build/example

# Python regression tests (no EDA tools required)
make test
```

By default the existing integration paths are retained: `mag/ip_pixel_array.mag`,
`src/ip_pixel_array.v`, `src/ip_pixel_array.nl.v`, `lib/ip_pixel_array.lib`,
`gds/ip_pixel_array.gds` and `lef/ip_pixel_array.lef`. The Makefile no longer
copies or overwrites config.yaml. Set CONFIG to the actual sensor configuration;
the default is still config.yaml. Isolated builds stage the required source
cells, scripts and schematic netlists and include a resolved configuration and
manifest of generated views. Use a fresh directory when changing the family,
cell source set or macro name. Source designs are never modified by generation.
Custom macro names require an isolated build.

Other targets: `mag`, `verilog`, `lib`, `gds`, `lvs`, `gdslvs`,
`drc` and `clean`. The legacy Python script names remain as compatibility
wrappers supporting `--config` and `--output`. For example:

```sh
python scripts/generate.py --config config.example.yaml --output build/example
```

## Configuration

```yaml
name: ip_pixel_array
technology: gf180mcuD
family: nd2ps_15um
array:
  rows: 16
  columns: 48
  outputs: 2
layout:
  rotation: 90
```

**columns is the total number of imaging columns** in the new format, not
columns per output. It must be divisible by outputs. Rotation is the
counterclockwise rotation of the complete hard macro. The original flat
configuration is still accepted; its columns parameter retains its original
per-output meaning. See config.legacy.example.yaml. Legacy geometric overrides
must match the selected family's physical footprints; create a family instead
of scaling an existing layout.

## IP library organisation

- `technologies/<technology>/technology.yaml`: Magic technology name, file
  coordinate unit, and logical-layer to Magic-layer map. Optional `pdk`,
  `magic.rcfile`, and `netgen_setup` select PDK installation paths (relative
  to PDK_ROOT or absolute). Defaults match the open_pdks directory convention.
- `technologies/<technology>/<family>/family.yaml`: architecture, X/Y pixel
  pitch, paths to hand-designed layout and schematic libraries, supply voltages,
  physical cell footprints, macro access windows, and Liberty integration
  estimates. Optional cell `pins` maps architecture pin names to physical
  schematic pin names. Cell geometry and access windows use micrometres.
- `scripts/generator/nd2ps.py`: ND2PS-specific placement and logical connectivity.
- `scripts/generator/backends.py`: technology-parameterised format writers.

The compiler works in integer nanometres and checks exact conversion to
the selected Magic file grid. It preserves Magic hierarchy, and derives
side frames, readout height, top filler count, external ports and overall
macro bounds from the cell footprints. The original cells lack FIXED_BBOX
and have mixed magscale declarations. The family therefore specifies
**nominal abutment footprints and port access windows**, not inferred mask
bounding boxes or auto-scaled child geometry.

For a new pixel pitch or PDK, add an IP family with independently designed
compatible cells and matching schematic netlists. Rectangular pitches are
supported by the placement model. This does not resize or port the actual
transistors, diodes, or wiring of existing IP. ND2PS currently requires one
pixel-width current source and dummy and fixed compatible heights for the
readout strip; a new architecture can implement different constraints.
The top filler must tile the remaining segment width exactly.

The Liberty values remain the original uncharacterised integration estimates
by default. Set `scale_with_array: true` in the family's liberty section to
enable a first-order proportional load estimate relative to reference_rows
and reference_columns; this is not extracted or characterised timing data.

## Validation

The original 48-column, 16-row, two-output layout and black-box Verilog are
byte-identical to the output of d19a7fa. Structural Verilog is equivalent
ignoring comments and whitespace. The Liberty library identifier now follows
the macro name and voltage_map uses the same case as the pg_pin voltage_name.

The software tests include golden regression hashes, rotations, port widths,
legal and illegal segment widths, old/new configuration compatibility, and
an isolated build. A synthetic alternative grid demonstrates physical-model
portability; it is **not** a fabricated or DRC/LVS-validated IP library.

Physical sign-off still requires the wafer.space environment:
```sh
make CONFIG=config.example.yaml BUILD_DIR=build/verification
make gdslvs CONFIG=config.example.yaml BUILD_DIR=build/verification
make drc CONFIG=config.example.yaml BUILD_DIR=build/verification
```

Do not treat software regression checks as physical sign-off. Check Magic
DRC feedback, macro and GDS LVS reports, and per-cell / abutment DRC for any
new family. PDK upgrades should use a fresh build directory (or clean first).
