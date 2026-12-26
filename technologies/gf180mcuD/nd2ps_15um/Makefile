include ../technology.mk

SCRIPTS_DIR := $(abspath ../../../scripts)
PYTHON ?= python
AVERIF ?= averif
PANDOC ?= pandoc
OPEN ?= $(if $(filter Darwin,$(shell uname -s)),open,xdg-open)
export PDK PDK_ROOT ARRAY_XSCHEMRC MODEL
export PYTHONPATH := $(abspath ../models):$(abspath sim):$(PYTHONPATH)

.DEFAULT_GOAL := verify
.NOTPARALLEL:
.DELETE_ON_ERROR:

IPS := ip_amplifier ip_column_switch ip_current_source ip_pixel_nd2ps ip_pixel_nd2ps_dummy ip_sigproc

# Xschem exports one subcircuit. Simulation includes omit the standalone .end.
SCHEMATIC_DEPS := $(wildcard xschem/ip_*.sch xschem/*.sym) xschem/xschemrc $(ARRAY_XSCHEMRC) $(MAKEFILE_LIST)
LVS_FILES := $(IPS:%=lvs/%.lvs.spice) lvs/ip_column_switch_first.lvs.spice

.PHONY: lvs sim
lvs: $(LVS_FILES)
	rm -f $(filter-out $(LVS_FILES),$(wildcard lvs/*.lvs.spice))
sim: $(IPS:%=xschem/simulation/%.spice)

lvs/%.lvs.spice: xschem/%.sch $(SCHEMATIC_DEPS)
	mkdir -p lvs xschem/simulation
	rm -f xschem/simulation/$*.lvs.spice
	cd xschem && xschem -x -q $*.sch --command "set lvs_netlist 0; set top_is_subckt 1; xschem netlist -file $*.lvs.spice"
	test -s xschem/simulation/$*.lvs.spice
	# Cut the 7 x 3 um 3T corner from the 13.5 um square diode, also in the dummy.
	sed "/diode_nd2ps_03v3/s/area='13\.5u *\* *13\.5u *'/area=0.16125n/" xschem/simulation/$*.lvs.spice > $@
	rm -f xschem/simulation/$*.lvs.spice

# Both layouts use the same schematic.
lvs/ip_column_switch_first.lvs.spice: lvs/ip_column_switch.lvs.spice
	sed 's/ip_column_switch/ip_column_switch_first/g' $< > $@

xschem/simulation/%.spice: lvs/%.lvs.spice
	mkdir -p xschem/simulation
	awk 'tolower($$1) != ".end"' $< > $@
	test -s $@

# ---- Layout extraction -----------------------------------------------------

LAYOUT_DEPS := $(shell find mag -name '*.mag' -type f) mag/.magicrc
EXTRACT := $(SCRIPTS_DIR)/eda/magic/tcl/extract_for_sim.tcl

.PHONY: parax
ifdef PROJECT_NAME
parax: parax/$(PROJECT_NAME).sim.spice parax/$(PROJECT_NAME)_parax.sim
else
parax: $(IPS:%=parax/%.sim.spice) $(IPS:%=parax/%_parax.sim)
endif

# A pattern rule with two targets builds both in one run.
parax/%.sim.spice parax/%_parax.sim: mag/%.mag $(LAYOUT_DEPS) $(EXTRACT) $(MAKEFILE_LIST)
	mkdir -p parax
	rm -f mag/$*.sim.spice mag/$*_parax.sim
	cd mag && magic -rcfile .magicrc -noconsole -dnull $(EXTRACT) $*
	test -s mag/$*.sim.spice
	test -s mag/$*_parax.sim
	mv mag/$*.sim.spice mag/$*_parax.sim parax/
	rm -f mag/$*.ext mag/$*_parax.res.ext mag/$*_parax.ext mag/$*_parax.nodes

# ---- Verification ----------------------------------------------------------

DUT ?= amplifier column_switch current_source pixel_nd2ps sigproc readout rnm
DUTS := $(DUT:ip_%=%)
VIEW ?= both
ifeq ($(VIEW),both)
VIEWS := schematic parax
else ifeq ($(VIEW),schematic)
VIEWS := schematic
else ifeq ($(VIEW),parax)
VIEWS := parax
else
$(error VIEW must be schematic, parax or both)
endif

# Only the loaded readout and RNM decks need the whole chain.
CELLS := $(filter-out readout rnm,$(DUTS))
ifneq ($(filter readout rnm,$(DUTS)),)
CELLS += column_switch current_source pixel_nd2ps sigproc
endif

.PHONY: models sim-netlist verify rnm-calibrate
models:
	$(MAKE) -C ../models SIM="$(abspath sim)"

sim-netlist: models
ifneq ($(VIEW),parax)
sim-netlist: $(CELLS:%=xschem/simulation/ip_%.spice)
endif
ifneq ($(VIEW),schematic)
sim-netlist: $(CELLS:%=parax/ip_%.sim.spice)
endif
# Pixel verification always biases the two columns with the schematic mirror.
ifneq ($(filter pixel_nd2ps,$(DUTS)),)
sim-netlist: xschem/simulation/ip_current_source.spice
endif

verify: sim-netlist
	@status=0; for dut in $(DUTS); do \
		for view in $(VIEWS); do \
			(cd sim/$$dut && $(AVERIF) run $$view --as $$view --force) || status=1; \
		done; \
	done; exit $$status

rnm-calibrate:
	$(MAKE) verify DUT=rnm VIEW=parax
	PYTHONPATH="$(SCRIPTS_DIR):$$PYTHONPATH" $(PYTHON) sim/rnm/export.py > rnm.yaml.tmp
	mv rnm.yaml.tmp rnm.yaml

# Report saved runs; does not rebuild or simulate.
.PHONY: verify-view
verify-view:
	$(PYTHON) $(SCRIPTS_DIR)/verification/report.py sim \
		--averif "$(AVERIF)" --pandoc "$(PANDOC)" --dut $(DUTS) --view $(VIEWS)
	$(OPEN) sim/verification.html

# ---- Cleanup ---------------------------------------------------------------

.PHONY: clean cleanlvs cleanparax cleansim
clean: cleanlvs cleanparax cleansim
cleanlvs: ; rm -rf lvs
cleanparax: ; rm -rf parax
cleansim: ; rm -f $(IPS:%=xschem/simulation/%.spice)
