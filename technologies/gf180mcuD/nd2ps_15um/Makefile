include ../technology.mk

SCRIPTS_DIR := $(abspath ../../../scripts)
PYTHON ?= python
AVERIF ?= averif
PANDOC ?= pandoc
OPEN ?= $(if $(filter Darwin,$(shell uname -s)),open,xdg-open)
export PDK PDK_ROOT ARRAY_XSCHEMRC MODEL
export PYTHONPATH := $(abspath ../models)$(if $(PYTHONPATH),:$(PYTHONPATH))

.DEFAULT_GOAL := verify
.NOTPARALLEL:
.DELETE_ON_ERROR:

IPS := $(basename $(notdir $(wildcard xschem/ip_*.sch)))

# ---- Xschem netlists -------------------------------------------------------

SCHEMATIC_DEPS := $(wildcard xschem/ip_*.sch xschem/*.sym) xschem/xschemrc $(ARRAY_XSCHEMRC) $(MAKEFILE_LIST)
# Both column-switch layouts share one schematic.
LVS_FILES := $(IPS:%=lvs/%.lvs.spice) lvs/ip_column_switch_first.lvs.spice
SIM_FILES := $(IPS:%=xschem/simulation/%.spice)
FIX = cat

# $(call netlist,file): netlist $*.sch into xschem/simulation/file
define netlist
mkdir -p $(@D) xschem/simulation
rm -f xschem/simulation/$(1)
cd xschem && xschem -x -q $*.sch --command "set lvs_netlist 0; set top_is_subckt 1; xschem netlist -file $(1)"
endef

.PHONY: lvs sim
lvs: $(LVS_FILES)
	rm -f $(filter-out $(LVS_FILES),$(wildcard lvs/*.lvs.spice))
sim: $(SIM_FILES)

lvs/%.lvs.spice: xschem/%.sch $(SCHEMATIC_DEPS)
	$(call netlist,$*.lvs.spice)
	$(FIX) < xschem/simulation/$*.lvs.spice > $@
	test -s $@
	rm -f xschem/simulation/$*.lvs.spice

# Simulation netlists are include files: strip the standalone .end.
xschem/simulation/%.spice: xschem/%.sch $(SCHEMATIC_DEPS)
	$(call netlist,$*.raw.spice)
	awk 'tolower($$1) != ".end"' xschem/simulation/$*.raw.spice | $(FIX) > $@
	test -s $@
	rm -f xschem/simulation/$*.raw.spice

lvs/ip_column_switch_first.lvs.spice: lvs/ip_column_switch.lvs.spice
	sed 's/ip_column_switch/ip_column_switch_first/g' $< > $@

# The 3T corner removes 7 x 3 um from the 13.5 um square. Perimeter stays 54 um.
# Both exports include the diode in the dummy's nested pixel definition.
PIXELS := $(foreach c,ip_pixel_nd2ps ip_pixel_nd2ps_dummy,lvs/$(c).lvs.spice xschem/simulation/$(c).spice)
$(PIXELS): FIX = sed "/diode_nd2ps_03v3/s/area='13\.5u *\* *13\.5u *'/area=0.16125n/"

# ---- Layout extraction -----------------------------------------------------

LAYOUT_DEPS := $(shell find mag -name '*.mag' -type f) mag/.magicrc
EXTRACT := $(SCRIPTS_DIR)/eda/magic/tcl/extract_for_sim.tcl

.PHONY: parax
parax: $(foreach c,$(or $(PROJECT_NAME),$(IPS)),parax/$(c).sim.spice parax/$(c)_parax.sim)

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

DUTS := $(patsubst sim/%/project.toml,%,$(wildcard sim/*/project.toml))
SELECTED := $(if $(DUT),$(DUT:ip_%=%),$(DUTS))
VIEW ?= both
VIEWS := $(if $(filter both,$(VIEW)),schematic parax,$(filter schematic parax,$(VIEW)))
$(if $(VIEWS),,$(error VIEW must be schematic, parax or both))

schematic := xschem/simulation/ip_%.spice
parax := parax/ip_%.sim.spice
# $(call netlists,cells): their netlists for the selected views
netlists = $(foreach v,$(VIEWS),$(patsubst %,$($(v)),$(1)))

.PHONY: verify verify-plan sim-netlist models $(DUTS)
verify: ACTION = run
verify-plan: ACTION = plan
verify verify-plan sim-netlist: $(SELECTED)

models:
	$(MAKE) -C ../models SIM="$(abspath sim)" all

$(DUTS): models
	$(if $(ACTION),cd sim/$@ || exit; status=0; for view in $(VIEWS); do \
		$(AVERIF) $(ACTION) $$view $(if $(filter run,$(ACTION)),--as $$view --force) || status=1; \
	done; exit $$status)

$(foreach d,$(DUTS),$(eval $(d): $(call netlists,$(d))))
# The pixel bench biases both columns with the schematic current mirror.
pixel_nd2ps: xschem/simulation/ip_current_source.spice
# The switch drives a matching-view signal processor in the readout bench.
column_switch: $(call netlists,sigproc current_source pixel_nd2ps)

# Report saved runs; does not rebuild or simulate.
.PHONY: verify-view
verify-view:
	$(PYTHON) $(SCRIPTS_DIR)/verification/report.py sim \
		--averif "$(AVERIF)" --pandoc "$(PANDOC)" --dut $(SELECTED) --view $(VIEWS)
	$(OPEN) sim/verification.html

.PHONY: rnm-calibrate
rnm-calibrate: models $(patsubst %,$(parax),column_switch sigproc current_source pixel_nd2ps)
	PYTHONPATH="$(SCRIPTS_DIR):$$PYTHONPATH" $(PYTHON) calibrate_rnm.py

# ---- Cleanup ---------------------------------------------------------------

.PHONY: clean cleanlvs cleanparax cleansim
clean: cleanlvs cleanparax cleansim
cleanlvs: ; rm -rf lvs
cleanparax: ; rm -rf parax
cleansim: ; rm -f $(SIM_FILES)