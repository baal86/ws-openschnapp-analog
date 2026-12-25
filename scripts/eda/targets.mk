# The root Makefile supplies validated selection variables in a temporary Make include.
.NOTPARALLEL:
PYTHON ?= python
BUILD_DIR ?= build
export PDK := $(PROCESS)
ifneq ($(strip $(PDK_ROOT)),)
override PDK_ROOT := $(abspath $(PDK_ROOT))
export PDK_ROOT
asset = $(if $(filter /%,$(1)),$(1),$(PDK_ROOT)/$(1))
export ARRAY_MAGICRC := $(call asset,$(MAGIC_RC_PATH))
export ARRAY_NETGEN_SETUP := $(call asset,$(NETGEN_PATH))
export ARRAY_KLAYOUT_DRC := $(if $(DRC_PATH),$(call asset,$(DRC_PATH)))
endif

.PHONY: test-rnm
test-rnm:
	@test -z "$(PROJECT_NAME)" || { echo "test-rnm requires an array configuration"; exit 1; }
	@grep -q '"rnm/' "$(BUILD_DIR)/manifest.json" || { echo "Missing RNM for this topology. Run make rnm-calibrate for the family."; exit 1; }
	cd "$(BUILD_DIR)/rnm" && \
		verilator --binary --timing --top-module tb "$(CELL).rnm.sv" "$(CELL).rnm_tb.sv" && ./obj_dir/Vtb

FAMILY_MAKE = $(MAKE) -C "$(IP_DIR)" PDK="$(PROCESS)" PDK_ROOT="$(PDK_ROOT)" \
	SCHEMATIC_DIR="$(IP_SCHEMATIC)" LAYOUT_DIR="$(IP_LAYOUT)"
.PHONY: lvs-netlists clean-family parax rnm-calibrate verify verify-plan verify-view sim-netlist
lvs-netlists:
	$(FAMILY_MAKE) lvs
clean-family:
	$(FAMILY_MAKE) clean
parax rnm-calibrate verify verify-plan verify-view sim-netlist:
	$(FAMILY_MAKE) $@

.PHONY: pdk gds lvs drc klayout_drc magic
pdk:
	@test -n "$(PDK_ROOT)" || { echo "Set PDK_ROOT to the installed PDK root"; exit 1; }

.PHONY: stage-lvs
lvs: stage-lvs
stage-lvs: pdk lvs-netlists
	$(PYTHON) scripts/generator/staging.py "$(IP_DIR)" "$(BUILD_DIR)"

ifeq ($(STAGED),yes)
gds lvs drc klayout_drc magic: pdk
	$(MAKE) -C "$(BUILD_DIR)/mag" PDK_ROOT="$(PDK_ROOT)" PROJECT_NAME="$(CELL)" $@
else
# A leaf editor must open the authoritative cell rather than a build copy.
magic: pdk $(IP_LAYOUT)/.magicrc $(ARRAY_MAGICRC)
	cd "$(IP_LAYOUT)" && magic -d CAIRO -rcfile .magicrc "$(CELL).mag"
endif
