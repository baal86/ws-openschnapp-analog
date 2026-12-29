CONFIG ?= config.yaml
PYTHON ?= python
BUILD_DIR ?= build
TECHNOLOGY_ROOT ?= technologies
PROJECT_NAME ?= $(shell yq '.name // ""' "$(CONFIG)")
TECHNOLOGY ?= $(shell yq '.technology // ""' "$(CONFIG)")
FAMILY ?= $(shell yq '.family // ""' "$(CONFIG)")
PDK ?= $(shell yq '.magic.pdk // ""' "$(TECHNOLOGY_ROOT)/$(TECHNOLOGY)/technology.yaml")

GEN = $(PYTHON) scripts/generate.py \
	--config "$(CONFIG)" --output "$(BUILD_DIR)" --technology-root "$(TECHNOLOGY_ROOT)" \
	$(if $(strip $(PROJECT_NAME)),--project-name "$(PROJECT_NAME)") \
	$(if $(strip $(TECHNOLOGY)),--technology "$(TECHNOLOGY)") \
	$(if $(strip $(FAMILY)),--family "$(FAMILY)")

.NOTPARALLEL:
.PHONY: all generate prepare mag verilog lib magic clean stage
all: gds lvs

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
	cd $(BUILD_DIR)/mag; PDK=$(PDK) magic -rcfile .magicrc -noconsole -dnull ../../scripts/eda/magic/tcl/update_gds_lef.tcl $(PROJECT_NAME)
	test -s $(BUILD_DIR)/gds/$(PROJECT_NAME).gds && test -s $(BUILD_DIR)/lef/$(PROJECT_NAME).lef

# Use a private, per-invocation include. Keep stdin available to interactive Magic.
run = set -e; settings=$$(mktemp); trap 'rm -f "$$settings"' EXIT; \
	$(GEN) --settings $(1) > "$$settings"; \
	$(MAKE) -f "$$settings" -f scripts/eda/targets.mk $(2)

# One generation for a multi-goal request such as test-rnm lvs drc.
layout_targets := test-rnm gds lvs drc klayout_drc
goals := $(or $(MAKECMDGOALS),all)
requested := $(filter $(layout_targets),$(patsubst all,gds lvs,$(goals)))

.PHONY: $(layout_targets) layout
$(layout_targets): layout
layout:
	@$(call run,layout,$(requested))

magic:
	@$(call run,editor,$@)

clean:
	rm -rf -- "$(BUILD_DIR)"
