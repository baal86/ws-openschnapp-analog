CONFIG ?= config.yaml
PYTHON ?= python
BUILD_DIR ?= build
TECHNOLOGY_ROOT ?= technologies
PROJECT_NAME ?= $(shell yq '.name // ""' "$(CONFIG)")
TECHNOLOGY ?=   $(shell yq '.technology // ""' "$(CONFIG)")
FAMILY ?=       $(shell yq '.family // ""' "$(CONFIG)")
PDK ?=          $(shell yq '.magic.pdk // ""' "$(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/technology.yaml")
KLAYOUT_DRC ?=  $(shell yq '.klayout.drc // ""' "$(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/technology.yaml")

GEN = $(PYTHON) scripts/generate.py \
	--config "$(CONFIG)" --output "$(BUILD_DIR)" --technology-root "$(TECHNOLOGY_ROOT)" \
	$(if $(strip $(PROJECT_NAME)),--project-name "$(PROJECT_NAME)") \
	$(if $(strip $(TECHNOLOGY)),--technology "$(TECHNOLOGY)") \
	$(if $(strip $(FAMILY)),--family "$(FAMILY)")

.NOTPARALLEL:
.PHONY: all generate prepare mag verilog lib magic clean stage gds lvs
all: stage generate gds lvs

stage: $(BUILD_DIR)/config.yaml
$(BUILD_DIR)/config.yaml:
	mkdir $(BUILD_DIR)
	cp $(CONFIG) $(BUILD_DIR)/config.yaml
	cp $(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/$(FAMILY)/mag $(BUILD_DIR)/mag -r


generate: stage prepare 
prepare:
	$(GEN)

mag:
	$(GEN) --views mag

verilog:
	$(GEN) --views v nl

lib:
	$(GEN) --views lib

gds: generate
	mkdir -p $(BUILD_DIR)/gds $(BUILD_DIR)/lef
	cd $(BUILD_DIR)/mag && PDK=$(PDK) magic -rcfile .magicrc -noconsole -dnull ../../$(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/scripts/update_gds_lef.tcl $(PROJECT_NAME)
	cd $(BUILD_DIR)/mag && test -s ../gds/$(PROJECT_NAME).gds 
	cd $(BUILD_DIR)/mag && test -s ../lef/$(PROJECT_NAME).lef

lvs: gds
	cd $(BUILD_DIR)/mag && PDK=$(PDK) magic -rcfile .magicrc -noconsole -dnull ../../$(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/scripts/extract_for_lvs.tcl $(PROJECT_NAME)
	cd $(BUILD_DIR)/mag && test -s $(PROJECT_NAME).lvs.spice
	cd $(BUILD_DIR)/mag && PDK=$(PDK) netgen -batch eval "set project $(PROJECT_NAME) ; source ../../$(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/scripts/lvs_netgen.tcl"
	cd $(BUILD_DIR)/mag && test -s lvs.report
	cd $(BUILD_DIR)/mag && ../../$(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/scripts/check_lvs_report.sh lvs.report

drc: gds
	cd $(BUILD_DIR)/mag && PDK=$(PDK) magic -rcfile .magicrc -noconsole -dnull ../../$(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/scripts/drc.tcl $(PROJECT_NAME) > drc.log
	cd $(BUILD_DIR)/mag && cat drc.log
	cd $(BUILD_DIR)/mag && grep -Fxq "Magic DRC: $(PROJECT_NAME) 0 rule groups" drc.log

klayout_drc: gds
	cd $(BUILD_DIR)/mag && klayout -b -r "$(PDK_ROOT)/$(PDK)/$(KLAYOUT_DRC)" -rd input=../gds/$(PROJECT_NAME).gds -rd report=../gds/$(PROJECT_NAME).lyrdb
	cd $(BUILD_DIR)/gds && ALLOWED_RULES="DCF.1a PL.8 M1.4 M2.4 M3.4 M4.4 M5.4 MT.3" python ../../$(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/scripts/check_klayout_drc.py $(PROJECT_NAME).lyrdb

clean:
	rm -rf -- "$(BUILD_DIR)"
