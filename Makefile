CONFIG ?= config.yaml
PYTHON ?= python
BUILD_DIR ?= build
TECHNOLOGY_ROOT ?= technologies
PROJECT_NAME ?= $(shell yq '.name // ""' "$(CONFIG)")
TECHNOLOGY ?=   $(shell yq '.technology // ""' "$(CONFIG)")
FAMILY ?=       $(shell yq '.family // ""' "$(CONFIG)")
PDK ?=          $(shell yq '.magic.pdk // ""' "$(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/technology.yaml")

GEN = $(PYTHON) scripts/generate.py \
	--config "$(CONFIG)" --output "$(BUILD_DIR)" --technology-root "$(TECHNOLOGY_ROOT)" \
	$(if $(strip $(PROJECT_NAME)),--project-name "$(PROJECT_NAME)") \
	$(if $(strip $(TECHNOLOGY)),--technology "$(TECHNOLOGY)") \
	$(if $(strip $(FAMILY)),--family "$(FAMILY)")

.NOTPARALLEL:
.PHONY: all generate prepare mag verilog lib magic clean stage gds lvs
all: stage generate gds lvs

stage:
	mkdir $(BUILD_DIR)
	cp $(CONFIG) $(BUILD_DIR)/config.yaml
	cp $(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/$(FAMILY)/mag $(BUILD_DIR)/mag -r


generate: prepare
prepare:
	$(GEN)

mag:
	$(GEN) --views mag

verilog:
	$(GEN) --views v nl

lib:
	$(GEN) --views lib

gds:
	mkdir -p $(BUILD_DIR)/gds $(BUILD_DIR)/lef
	cd $(BUILD_DIR)/mag && PDK=$(PDK) magic -rcfile .magicrc -noconsole -dnull ../../scripts/eda/magic/tcl/update_gds_lef.tcl $(PROJECT_NAME)
	cd $(BUILD_DIR)/mag && test -s ../gds/$(PROJECT_NAME).gds 
	cd $(BUILD_DIR)/mag && test -s ../lef/$(PROJECT_NAME).lef

lvs:
	cd $(BUILD_DIR)/mag && PDK=$(PDK) magic -rcfile .magicrc -noconsole -dnull ../../scripts/eda/magic/tcl/extract_for_lvs.tcl $(PROJECT_NAME)
	cd $(BUILD_DIR)/mag && test -s $(PROJECT_NAME).lvs.spice
	cd $(BUILD_DIR)/mag && PDK=$(PDK) netgen -batch eval "set project $(PROJECT_NAME) ; source ../../scripts/eda/magic/tcl/lvs_netgen.tcl"
	cd $(BUILD_DIR)/mag && test -s lvs.report
	cd $(BUILD_DIR)/mag && ../../scripts/eda/magic/tcl/check_lvs_report.sh lvs.report

clean:
	rm -rf -- "$(BUILD_DIR)"
