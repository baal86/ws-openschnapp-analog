# Shared leaf-IP netlist generation and Averif orchestration.
# Include from a family Makefile; keep family-specific LVS fixes there.
.DEFAULT_GOAL := lvs
.NOTPARALLEL:
.DELETE_ON_ERROR:

SCHEMATIC_DIR ?= xschem
LAYOUT_DIR ?= mag
SIM_DIR ?= sim
MODELS_DIR ?= ../models
export PYTHONPATH := $(abspath $(MODELS_DIR))$(if $(PYTHONPATH),:$(PYTHONPATH))
PROFILE ?= quick
SCAN ?= target
export PROFILE SCAN
AVERIF ?= averif
GLOW ?= glow
PANDOC ?= pandoc
OPEN ?= $(if $(filter Darwin,$(shell uname -s)),open,xdg-open)
MC ?= 100
SEED ?= 42
export MC SEED PDK PDK_ROOT

IP_FILES := $(wildcard $(SCHEMATIC_DIR)/ip_*.sch)
SCHEMATIC_DEPS := $(IP_FILES) $(wildcard $(SCHEMATIC_DIR)/*.sym) $(SCHEMATIC_DIR)/xschemrc $(MAKEFILE_LIST)
LAYOUT_DEPS := $(shell find "$(LAYOUT_DIR)" -name '*.mag' -type f) $(LAYOUT_DIR)/.magicrc
LVS_FILES := $(patsubst $(SCHEMATIC_DIR)/%.sch,lvs/%.lvs.spice,$(IP_FILES)) $(LVS_EXTRA)
PARAX_CELLS := $(basename $(notdir $(IP_FILES)))
SIM_FILES := $(patsubst $(SCHEMATIC_DIR)/%.sch,$(SCHEMATIC_DIR)/simulation/%.spice,$(IP_FILES))

# Xschem writes into its local simulation directory. Generate atomically,
# and strip the standalone .end only for simulation include files.
LVS_FILTER = cat
SIM_FILTER = awk 'tolower($$1) != ".end" {print}'
.PHONY: lvs parax sim clean cleanlvs cleanparax cleansim
lvs: $(LVS_FILES)
	@for f in $(filter-out $(LVS_FILES),$(wildcard lvs/*.lvs.spice)); do rm -f "$$f"; done

lvs/%.lvs.spice: $(SCHEMATIC_DIR)/%.sch $(SCHEMATIC_DEPS)
	mkdir -p lvs "$(SCHEMATIC_DIR)/simulation"
	rm -f "$(SCHEMATIC_DIR)/simulation/$*.lvs.spice"
	cd "$(SCHEMATIC_DIR)" && xschem -x -q "$*.sch" --command "set lvs_netlist 0; set top_is_subckt 1; xschem netlist -file $*.lvs.spice"
	$(LVS_FILTER) < "$(SCHEMATIC_DIR)/simulation/$*.lvs.spice" > "$@.tmp"
	test -s "$@.tmp"
	mv "$@.tmp" "$@"
	rm -f "$(SCHEMATIC_DIR)/simulation/$*.lvs.spice"

parax_cells = $(if $(PROJECT_NAME),$(PROJECT_NAME),$(PARAX_CELLS))
parax: $(foreach cell,$(parax_cells),parax/$(cell).sim.spice parax/$(cell)_parax.sim)

parax/%.sim.spice parax/%_parax.sim &: $(LAYOUT_DIR)/%.mag $(LAYOUT_DEPS) $(SCRIPTS_DIR)/magic/tcl/extract_for_sim.tcl $(MAKEFILE_LIST)
	mkdir -p parax
	rm -f "$(LAYOUT_DIR)/$*.sim.spice" "$(LAYOUT_DIR)/$*_parax.sim"
	cd "$(LAYOUT_DIR)" && magic -rcfile .magicrc -noconsole -dnull "$(SCRIPTS_DIR)/magic/tcl/extract_for_sim.tcl" "$*"
	test -s "$(LAYOUT_DIR)/$*.sim.spice"
	test -s "$(LAYOUT_DIR)/$*_parax.sim"
	mv "$(LAYOUT_DIR)/$*_parax.sim" parax/
	mv "$(LAYOUT_DIR)/$*.sim.spice" "parax/$*.sim.spice"
	rm -f "$(LAYOUT_DIR)/$*.ext" "$(LAYOUT_DIR)/$*_parax.res.ext" "$(LAYOUT_DIR)/$*_parax.ext" "$(LAYOUT_DIR)/$*_parax.nodes"

sim: $(SIM_FILES)

$(SCHEMATIC_DIR)/simulation/%.spice: $(SCHEMATIC_DIR)/%.sch $(SCHEMATIC_DEPS)
	mkdir -p "$(SCHEMATIC_DIR)/simulation"
	rm -f "$(SCHEMATIC_DIR)/simulation/$*.raw.spice"
	cd "$(SCHEMATIC_DIR)" && xschem -x -q "$*.sch" --command "set lvs_netlist 0; set top_is_subckt 1; xschem netlist -file $*.raw.spice"
	$(SIM_FILTER) < "$(SCHEMATIC_DIR)/simulation/$*.raw.spice" > "$@.tmp"
	test -s "$@.tmp"
	mv "$@.tmp" "$@"
	rm -f "$(SCHEMATIC_DIR)/simulation/$*.raw.spice"

cleanlvs:
	rm -rf lvs
cleanparax:
	rm -rf parax
cleansim:
	rm -f $(SIM_FILES)
clean: cleanlvs cleanparax cleansim

# Discover Averif projects from project.toml, rather than duplicating a list.
projects := $(notdir $(patsubst %/project.toml,%,$(wildcard $(SIM_DIR)/*/project.toml)))
selected := $(if $(DUT),$(patsubst ip_%,%,$(DUT)),$(projects))
ifneq ($(filter-out $(projects),$(selected)),)
$(error Unknown DUT. Choose one of $(projects))
endif
ifneq ($(strip $(CHECK)),)
ifneq ($(words $(selected)),1)
$(error Select a single DUT with CHECK)
endif
endif

VIEW ?= schematic
ifeq ($(VIEW),both)
views := schematic parax
else ifeq ($(VIEW),schematic)
views := schematic
else ifeq ($(VIEW),parax)
views := $(VIEW)
else
$(error VIEW must be schematic, parax or both)
endif

schematic = $(SCHEMATIC_DIR)/simulation/ip_$(1).spice
parax = parax/ip_$(1).sim.spice
filters = $(if $(CHECK),--only "$(CHECK)")

.PHONY: verify verify-plan sim-netlist models $(projects)
verify: action = run
verify-plan: action = plan
verify verify-plan sim-netlist: $(selected)

models:
	$(MAKE) -C "$(MODELS_DIR)" SIM="$(abspath $(SIM_DIR))" all

# Secondary expansion selects each project's prerequisites using its name.
.SECONDEXPANSION:
$(projects): models $$(foreach v,$$(views),$$(call $$(v),$$@))
	$(if $(action),cd "$(SIM_DIR)/$@" && { status=0; for view in $(views); do \
		$(AVERIF) $(action) "$$view" $(filters) \
			$(if $(filter run,$(action)),--as "$$view" --force) || status=1; \
	done; exit $$status; })

# Read saved invocations rather than rebuilding the DUT or running simulations.
.PHONY: verify-show verify-view
verify-show verify-view:
	@set -e; for dut in $(selected); do \
		for view in $(views); do \
			(cd "$(SIM_DIR)/$$dut"; \
				scorecard=$$($(AVERIF) show "$$view" --path) || exit 1; \
				if [ "$@" = verify-show ]; then \
					printf '\n=== %s / %s ===\n' "$$dut" "$$view"; \
					if command -v "$(GLOW)" >/dev/null 2>&1; then \
						$(GLOW) "$$scorecard"; \
					else \
						cat "$$scorecard"; \
					fi; \
				else \
					cd "$$(dirname "$$scorecard")"; \
					$(PANDOC) --from=gfm --standalone --embed-resources \
						--metadata title="Averif: $$dut / $$view" \
						-o scorecard.html scorecard.md; \
					$(OPEN) "$$PWD/scorecard.html" & \
				fi); \
		done; \
	done
