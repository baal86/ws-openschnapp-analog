include ../technology.mk

.NOTPARALLEL:
.DELETE_ON_ERROR:
.NOTINTERMEDIATE: lvs/%.lvs.spice mag/%.lvs.spice

PROJECT_NAME 	?= ip_pixel_nd2ps
TECH_SCRIPT_DIR ?= $(abspath ../scripts)
PDK 			?= $(shell yq '.magic.pdk // ""' "../technology.yaml")

# Make Magic

magic: mag/$(PROJECT_NAME).mag
	cd mag && magic -d CAIRO -rcfile .magicrc $(PROJECT_NAME).mag

# Make LVS

lvs/%.lvs.spice: xschem/%.sch
	mkdir -p lvs xschem/simulation
	cd xschem && PDK=$(PDK) xschem -x -q $*.sch --command "set lvs_netlist 0; set top_is_subckt 1; xschem netlist -file $*.lvs.spice"
	test -s xschem/simulation/$*.lvs.spice
	mv xschem/simulation/$*.lvs.spice lvs/$*.lvs.spice

lvs/ip_pixel_nd2ps.lvs.spice: xschem/ip_pixel_nd2ps.sch
	mkdir -p lvs xschem/simulation
	cd xschem && PDK=$(PDK) xschem -x -q ip_pixel_nd2ps.sch --command "set lvs_netlist 0; set top_is_subckt 1; xschem netlist -file ip_pixel_nd2ps.lvs.spice"
	test -s xschem/simulation/ip_pixel_nd2ps.lvs.spice
	mv xschem/simulation/ip_pixel_nd2ps.lvs.spice lvs/ip_pixel_nd2ps.lvs.spice
	sed -i "/diode_nd2ps_03v3/s/area='13\.5u *\* *13\.5u *'/area=0.16125n/" $@

lvs/ip_column_switch_first.lvs.spice: lvs/ip_column_switch.lvs.spice
	rm -f lvs/ip_column_switch_first.lvs.spice
	cp lvs/ip_column_switch.lvs.spice lvs/ip_column_switch_first.lvs.spice
	sed -i 's/\bip_column_switch\b/ip_column_switch_first/g' lvs/ip_column_switch_first.lvs.spice

mag/%.lvs.spice: mag/%.mag
	cd mag && magic -rcfile .magicrc -noconsole -dnull $(TECH_SCRIPT_DIR)/extract_for_lvs.tcl $*
	test -s "$@"
	rm -f mag/*.ext

mag/%.lvs.report: mag/%.lvs.spice lvs/%.lvs.spice
	rm -f mag/lvs.report
	cd mag && PDK=$(PDK) netgen -batch eval "set project $* ; source $(TECH_SCRIPT_DIR)/lvs_netgen.tcl"
	mv mag/lvs.report $@
	$(TECH_SCRIPT_DIR)/check_lvs_report.sh $@
	
lvs: mag/$(PROJECT_NAME).lvs.report
	
checkusage:
	python $(TECH_SCRIPT_DIR)/check_usage.py

# Make parax

parax/%.sim.spice parax/%_parax.sim: mag/%.mag
	mkdir -p parax
	rm -f mag/$*.sim.spice mag/$*_parax.sim
	cd mag && magic -rcfile .magicrc -noconsole -dnull $(TECH_SCRIPT_DIR)/extract_for_sim.tcl $*
	test -s mag/$*.sim.spice
	test -s mag/$*_parax.sim
	mv mag/$*.sim.spice mag/$*_parax.sim parax/
	rm -f mag/$*.ext mag/$*_parax.res.ext mag/$*_parax.ext mag/$*_parax.nodes

parax: parax/$(PROJECT_NAME).sim.spice parax/$(PROJECT_NAME)_parax.sim

sim/%.sim.spice: xschem/%.sch
	mkdir -p lvs xschem/simulation sim
	cd xschem && PDK=$(PDK) xschem -x -q $*.sch --command "set lvs_netlist 0; set top_is_subckt 1; xschem netlist -file $*.sim.spice"
	test -s xschem/simulation/$*.sim.spice
	mv xschem/simulation/$*.sim.spice sim/$*.sim.spice

# .PHONY: lvs sim
# lvs: $(LVS_FILES)
# 	rm -f $(filter-out $(LVS_FILES),$(wildcard lvs/*.lvs.spice))
# sim: $(IPS:%=xschem/simulation/%.spice)

# xschem/simulation/%.spice: lvs/%.lvs.spice
# 	mkdir -p xschem/simulation
# 	awk 'tolower($$1) != ".end"' $< > $@
# 	test -s $@





# # ---- Verification ----------------------------------------------------------

# DUT ?= amplifier column_switch current_source pixel_nd2ps sigproc readout rnm
# DUTS := $(DUT:ip_%=%)
# VIEW ?= both
# ifeq ($(VIEW),both)
# VIEWS := schematic parax
# else ifeq ($(VIEW),schematic)
# VIEWS := schematic
# else ifeq ($(VIEW),parax)
# VIEWS := parax
# else
# $(error VIEW must be schematic, parax or both)
# endif

# # Only the loaded readout and RNM decks need the whole chain.
# CELLS := $(filter-out readout rnm,$(DUTS))
# ifneq ($(filter readout rnm,$(DUTS)),)
# CELLS += column_switch current_source pixel_nd2ps sigproc
# endif

# .PHONY: models sim-netlist verify rnm-calibrate
# models:
# 	$(MAKE) -C ../models SIM="$(abspath sim)"

# sim-netlist: models
# ifneq ($(VIEW),parax)
# sim-netlist: $(CELLS:%=xschem/simulation/ip_%.spice)
# endif
# ifneq ($(VIEW),schematic)
# sim-netlist: $(CELLS:%=parax/ip_%.sim.spice)
# endif
# # Pixel verification always biases the two columns with the schematic mirror.
# ifneq ($(filter pixel_nd2ps,$(DUTS)),)
# sim-netlist: xschem/simulation/ip_current_source.spice
# endif

# verify: sim-netlist
# 	@status=0; for dut in $(DUTS); do \
# 		for view in $(VIEWS); do \
# 			(cd sim/$$dut && $(AVERIF) run $$view --as $$view --force) || status=1; \
# 		done; \
# 	done; exit $$status

# rnm-calibrate:
# 	$(MAKE) verify DUT=rnm VIEW=parax
# 	PYTHONPATH="$(SCRIPTS_DIR):$$PYTHONPATH" $(PYTHON) sim/rnm/export.py > rnm.yaml.tmp
# 	mv rnm.yaml.tmp rnm.yaml

.PHONY: clean checkusage
clean:
	rm -f mag/*.lvs.*
	rm -f lvs/*
	rm -f parax/* 
