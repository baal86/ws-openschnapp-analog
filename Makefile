CONFIG ?= config.yaml
PYTHON ?= python
BUILD_DIR ?= build
TECHNOLOGY_ROOT ?= technologies
PROJECT_NAME 	?= $(shell yq '.name // ""' "$(CONFIG)")
TECHNOLOGY 		?= $(shell yq '.technology // ""' "$(CONFIG)")
FAMILY 			?= $(shell yq '.family // ""' "$(CONFIG)")

KLAYOUT_DRC 	?= $(shell yq '.klayout.drc // ""' "$(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/technology.yaml")
TECH_SCRIPT_DIR ?= $(abspath ./$(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/scripts)
ALLOWED_RULES 	?= $(shell yq '.klayout.allowed_rules // ""' "$(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/technology.yaml")
GDS 			:= $(BUILD_DIR)/gds/$(PROJECT_NAME).gds
LEF 			:= $(BUILD_DIR)/lef/$(PROJECT_NAME).lef
GENERATED 		:= $(BUILD_DIR)/.generated


TECH_CONFIG     := $(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/technology.yaml

PDK             ?= $(shell yq '.magic.pdk' "$(TECH_CONFIG)")
PDK_COMMIT      ?= $(shell yq '.ciel.commit' "$(TECH_CONFIG)")
PDK_LIBRARIES   ?= $(shell yq '.ciel.libraries | join(" ")' "$(TECH_CONFIG)")

empty :=
space := $(empty) $(empty)

.PHONY: clone-pdk pdk-cache-key
clone-pdk:
	ciel enable $(PDK_COMMIT) \
		--pdk-root "$(PDK_ROOT)" \
		--pdk $(PDK) \
		--include-libraries $(PDK_LIBRARIES)

pdk-cache-key:
	@echo "$(PDK)-$(PDK_COMMIT)-$(subst $(space),-,$(PDK_LIBRARIES))"


GEN = $(PYTHON) scripts/generate.py

.NOTPARALLEL:
.PHONY: all generate prepare mag verilog lib magic clean stage gds lvs magic_drc klayout_drc test_rnm
all: stage generate gds lvs


.DELETE_ON_ERROR:

$(GENERATED): $(BUILD_DIR)/config.yaml $(CONFIG)
	$(GEN)
	touch $@

prepare: $(GENERATED)
generate: $(GENERATED)

stage: $(BUILD_DIR)/config.yaml
$(BUILD_DIR)/config.yaml: $(CONFIG)
	mkdir -p $(BUILD_DIR)/mag
	cp -r $(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/$(FAMILY)/mag/. $(BUILD_DIR)/mag/
	cp $(CONFIG) $@

mag verilog lib: generate

gds: $(GDS) $(LEF)
$(GDS) $(LEF) &: $(GENERATED)
	mkdir -p $(BUILD_DIR)/gds $(BUILD_DIR)/lef
	cd $(BUILD_DIR)/mag && PDK=$(PDK) magic -rcfile .magicrc -noconsole -dnull $(TECH_SCRIPT_DIR)/update_gds_lef.tcl $(PROJECT_NAME)
	cd $(BUILD_DIR)/mag && test -s ../gds/$(PROJECT_NAME).gds 
	cd $(BUILD_DIR)/mag && test -s ../lef/$(PROJECT_NAME).lef

lvs: gds
	cd $(BUILD_DIR)/mag && PDK=$(PDK) magic -rcfile .magicrc -noconsole -dnull $(TECH_SCRIPT_DIR)/extract_for_lvs.tcl $(PROJECT_NAME)
	cd $(BUILD_DIR)/mag && test -s $(PROJECT_NAME).lvs.spice
	cd $(BUILD_DIR)/mag && PDK=$(PDK) netgen -batch eval "set project $(PROJECT_NAME) ; source $(TECH_SCRIPT_DIR)/lvs_netgen.tcl"
	cd $(BUILD_DIR)/mag && test -s lvs.report
	cd $(BUILD_DIR)/mag && $(TECH_SCRIPT_DIR)/check_lvs_report.sh lvs.report

magic_drc: gds
	cd $(BUILD_DIR)/mag && PDK=$(PDK) magic -rcfile .magicrc -noconsole -dnull $(TECH_SCRIPT_DIR)/drc.tcl $(PROJECT_NAME) > drc.log
	cd $(BUILD_DIR)/mag && cat drc.log
	cd $(BUILD_DIR)/mag && grep -Fxq "Magic DRC: $(PROJECT_NAME) 0 rule groups" drc.log

klayout_drc: gds
	cd $(BUILD_DIR)/mag && klayout -b -r "$(PDK_ROOT)/$(PDK)/$(KLAYOUT_DRC)" -rd input=../gds/$(PROJECT_NAME).gds -rd report=../gds/$(PROJECT_NAME).lyrdb
	cd $(BUILD_DIR)/gds && ALLOWED_RULES="$(ALLOWED_RULES)" python $(TECH_SCRIPT_DIR)/check_klayout_drc.py $(PROJECT_NAME).lyrdb

clean:
	rm -rf -- "$(BUILD_DIR)"

test_rnm: $(GENERATED)
	@test -s "$(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/$(FAMILY)/rnm.yaml" && test -s "$(BUILD_DIR)/rnm/$(PROJECT_NAME).rnm_tb.sv" || { echo "RNM unavailable for this family and topology"; exit 1; }
	cd "$(BUILD_DIR)/rnm" && verilator --binary --timing --trace --top-module tb "$(PROJECT_NAME).rnm.sv" "$(PROJECT_NAME).rnm_tb.sv" && ./obj_dir/Vtb
